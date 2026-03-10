from pymongo import MongoClient
from pymongo.operations import SearchIndexModel

from ai4hr_process.utils.mongo_utils import get_database
from ai4hr_process.utils.index_filtres_utils import get_filtered_id
from ai4hr_process.utils.global_utils import export_json,lecture_json

from collections import defaultdict

import json
import pandas as pd

from sentence_transformers import SentenceTransformer
import numpy as np
from pymongo.errors import OperationFailure




#---------------------------------------------------------------------------------------------------------------------------------
# Recherche lexicale  avec filtres sur profil_id
#---------------------------------------------------------------------------------------------------------------------------------

def search_lexical(
    collection,
    mission_text: str,
    k_text: int = 10,
    filter_profil: list[str] | None = None,
    lexical_threshold : float = 0.7
):
    """
    Recherche lexicale avec filtres sur profil_id.
    
    Args:
        mission_text: texte de la mission (question utilisateur)
        k_text: nombre de résultats à retourner
        filter_profil: liste de profil_id à inclure dans la recherche si on veut filtrer
        lexical_threshold: seuil minimal de score lexical normalisé pour filtrer les résultats

    Returns:
        Liste de documents (chunks) avec score lexical normalisé au-dessus du seuil
    """

    #définition du must i.e la question User et la manière de la rechercher
    must_definition = [{
            "text": {
                "query": mission_text,
                "path": "chunk_text",
                "fuzzy": {"maxEdits": 2,"prefixLength": 2 }
                    }
                        }
                    ]
    
    #définition du filter i.e les profil_id à inclure
    filter_definition = []
    if filter_profil:
        filter_definition.append({
            "compound": {
                "should": [
                    {
                        "term": {
                            "path": "profil_id",
                            "query": pid
                        }
                    }
                    for pid in filter_profil
                ],
                "minimumShouldMatch": 1
            }
        })
    
    #définition de la requête de recherche    
    search_stage = {
        "$search": {
            "index": "index_lexical",
            "compound": {
                "must": must_definition,
                "filter": filter_definition,
            }
        }
    }

    #construction de la pipeline de recherche
    pipeline = [
        search_stage,
        {"$limit": k_text},
        {
            "$project": {
                "_id": 0,
                "profil_id": 1,
                "section_dt": 1,
                "chunk_text": 1,
                "lexical_score": {"$meta": "searchScore"}
            }
        }
    ]

    try:
        cursor_search = collection.aggregate(pipeline)        
        result = list(cursor_search)
    except OperationFailure as e:
        print(f"Atlas Search not supported, falling back to local search: {e}")
        # Fallback to standard regex search
        query = {"chunk_text": {"$regex": mission_text, "$options": "i"}}
        if filter_profil:
            query["profil_id"] = {"$in": filter_profil}
        
        cursor_search = collection.find(query).limit(k_text)
        result = []
        for doc in cursor_search:
            result.append({
                "profil_id": doc["profil_id"],
                "section_dt": doc["section_dt"],
                "chunk_text": doc["chunk_text"],
                "lexical_score": 1.0  # Simple score for regex matches
            })
    
    #2 normalisation des scores lexicaux entre 0 et 1
    max_lexical_score = max(doc.get("lexical_score", 0) for doc in result) if result else 1
    if max_lexical_score > 0:
        for doc in result:
            doc["lexical_score_normalized"] = doc.get("lexical_score", 0) / max_lexical_score

    seuil_resultats = [res for res in result if res['lexical_score_normalized'] >= lexical_threshold]
    distinct_ids = set(doc["profil_id"] for doc in seuil_resultats)

    print(f"\nRésultats recherche lexicale : \nSur un objectif de {k_text} chunks lexicaux : {len(result)} chunks trouvés, {len(seuil_resultats)} au-dessus du seuil de {lexical_threshold},\nsoit {len(distinct_ids)} profils distincts.")

    return seuil_resultats

#---------------------------------------------------------------------------------------------------------------------------------
# Recherche sémantique  avec filtres sur profil_id
#---------------------------------------------------------------------------------------------------------------------------------

def search_semantique(
    collection,
    mission_embedding: list[float],
    num_candidates: int = 100,
    k_vector: int = 10,
    filter_profil: list[str] | None = None,
    semantic_threshold : float = 0.7
                    ):
    
    """
    Recherche semantique avec filtres sur profil_id.
    
    Args:
        mission_embedding: embedding de la mission (question utilisateur)
        num_candidates: nombre de candidats à considérer pour le vector search (i.e proche de l'embedding de l'user)
        k_vector: nombre de résultats à retourner
        filter_profil: liste de profil_id à inclure dans la recherche si on veut filtrer
        semantic_threshold: seuil minimal de score lexical normalisé pour filtrer les résultats

    Returns:
        Liste de documents (chunks) avec score semantique au-dessus du seuil
    """
    
    vector_search = {
        "$vectorSearch": {
            "index": "index_semantique",
            "path": "embedding",
            "queryVector": mission_embedding,
            "numCandidates": num_candidates,
            "limit": k_vector,
        }
    }

    # Filtre appliqué AU MOMENT du vector search
    if filter_profil:
        vector_search["$vectorSearch"]["filter"] = {
            "profil_id": {"$in": filter_profil}
        }

    pipeline = [
        vector_search,
        {
            "$project": {
                "_id": 0,
                "profil_id": 1,
                "section_dt": 1,
                "chunk_text": 1,
                "semantic_score": {"$meta": "vectorSearchScore"},
            }
        }
    ]

    try:
        cursor_search = collection.aggregate(pipeline)        
        result = list(cursor_search)
    except OperationFailure as e:
        print(f"Atlas Vector Search not supported, falling back to local search: {e}")
        # Fallback to in-memory cosine similarity
        query = {}
        if filter_profil:
            query["profil_id"] = {"$in": filter_profil}
        
        # Fetch all candidate embeddings
        all_docs = list(collection.find(query, {"profil_id": 1, "section_dt": 1, "chunk_text": 1, "embedding": 1, "_id": 0}))
        
        if not all_docs:
            return []
            
        # Calculate cosine similarity in Python
        q_vec = np.array(mission_embedding)
        norm_q = np.linalg.norm(q_vec)
        
        scored_docs = []
        for doc in all_docs:
            if "embedding" not in doc or not doc["embedding"]:
                continue
            d_vec = np.array(doc["embedding"])
            norm_d = np.linalg.norm(d_vec)
            if norm_q > 0 and norm_d > 0:
                score = np.dot(q_vec, d_vec) / (norm_q * norm_d)
            else:
                score = 0.0
            
            doc["semantic_score"] = float(score)
            scored_docs.append(doc)
            
        # Sort and limit
        scored_docs.sort(key=lambda x: x["semantic_score"], reverse=True)
        result = scored_docs[:k_vector]

    seuil_resultats = [res for res in result if res['semantic_score'] >= semantic_threshold]

    distinct_ids = set(doc["profil_id"] for doc in seuil_resultats)

    print(f"\nRésultats recherche sémantique : \nSur un objectif de {k_vector} chunks semantiques : {len(result)} chunks trouvés, {len(seuil_resultats)} au-dessus du seuil de {semantic_threshold},\nsoit {len(distinct_ids)} profils distincts.")

    return seuil_resultats

#---------------------------------------------------------------------------------------------------------------------------------
# Embedding de la question User
#---------------------------------------------------------------------------------------------------------------------------------

#Définition et embedding de la mission = question utilisateur


# ── Global model cache (loaded once, reused across requests) ──────────────
_embedding_model_cache: dict[str, "SentenceTransformer"] = {}


def embedding_user(mission_text: str, embedding_model="Qwen/Qwen3-Embedding-0.6B"):
    """
    Embedding de la mission (question utilisateur) avec le modèle défini.
    
    Args:
        mission_text: texte de la mission (question utilisateur)
    Returns:
        mission_embedding: embedding de la mission
    """
    global _embedding_model_cache

    import os
    from dotenv import load_dotenv
    load_dotenv()

    token = os.getenv("HF_TOKEN")

    # Use CPU in Docker (no GPU available); reuse cached model to avoid re-downloading
    if embedding_model not in _embedding_model_cache:
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _embedding_model_cache[embedding_model] = SentenceTransformer(
            embedding_model, device=device, token=token
        )

    model = _embedding_model_cache[embedding_model]

    emb = model.encode(mission_text)

    if len(emb.shape) == 2:
        emb = emb[0]

    mission_embedding = emb.astype("float64").tolist()

    return mission_embedding

#---------------------------------------------------------------------------------------------------------------------------------
# Recherche hybride
#---------------------------------------------------------------------------------------------------------------------------------


#-------------------------------------------------------------------------------------------------------------
# "normalize_section" : Renommer les sections chunkées (skills_chunk1, skills_chunk2, etc.) vers les clés de SECTION_WEIGHTS (par exemple "skills")
#-------------------------------------------------------------------------------------------------------------

def normalize_section(section_dt: str,LISTE_POIDS) -> str | None:
    """
    Normalise les sections DT vers les clés attendues dans SECTION_WEIGHTS.
    """
    section = section_dt.lower().strip()

    if section.startswith("skills"):
        return "skills"
    if section.startswith("experience"):
        return "experiences"

    # fallback : section exacte si connue
    if section in LISTE_POIDS:
        return section

    return None  # section ignorée


#-------------------------------------------------------------------------------------------------------------
# "score_by_profil" : Fonction pour agréger les scores par profil via moyenne pondérée des scores des chunks
#-------------------------------------------------------------------------------------------------------------

def score_by_profil(source : str,
                    input_chunk_retrieval : str | list[dict] | None = None ,
                    score_name_input : str = None,
                    LISTE_POIDS : dict = {}
                    ) -> list[dict]:
    """
    Agrège les scores par profil avec pondération par section_dt.
    
    Args:
        search_result: liste de documents (chunks) issus de la recherche vectorielle / semantique
        score_name: nom du champ de score initial dans les documents (ex: "semantic_score")
    
    Returns:
        Liste de profils avec score final pondéré + détail des contributions par chunk.
    """

    #0 Traitement du input : lecture des json si besoin
    if isinstance(input_chunk_retrieval,str) and input_chunk_retrieval.endswith(".json"):
        input_chunk = lecture_json(input_chunk_retrieval)
    else :
        input_chunk = input_chunk_retrieval


    # 1. Grouper par profil_id
    profils = defaultdict(list)
    for doc in input_chunk:
        profils[doc['profil_id']].append(doc)

    # 2. Traitement profil par profil
    aggregated_results = []
    for profil_id, profil_chunks in profils.items():
        
        # Grouper les chunks par section
        section_groups = defaultdict(list)
        for c in profil_chunks:
            section = normalize_section(c["section_dt"],LISTE_POIDS)
            if section:
                section_groups[section].append(c)
         

        # 3. Calcul du poids total disponible (sections présentes)
        total_section_weight = sum(
            LISTE_POIDS[section]
            for section in section_groups.keys()
        )

        if total_section_weight == 0:
            continue  # sécurité

        profil_score = 0.0
        chunks_info = []

        # 4. Calcul du score pondéré
        for section, section_chunks in section_groups.items():

            # Renormalisation du poids de la section
            normalized_section_weight = (
                LISTE_POIDS[section] / total_section_weight
            )

            # Répartition sur les chunks de la section
            weight_per_chunk = normalized_section_weight / len(section_chunks)

            for chunk in section_chunks:
                contribution = weight_per_chunk * chunk[score_name_input]
                profil_score += contribution

                chunks_info.append({
                    "section": section,
                    "section_dt": chunk["section_dt"],
                    "chunk_score": chunk[score_name_input],
                    "chunk_weight": weight_per_chunk,
                    "contribution": contribution,
                    "chunk_text": chunk["chunk_text"]
                })

        aggregated_results.append({
            "search_source" : source,
            "profil_id": profil_id,
            "profil_score": profil_score,
            "scoring_mode" : "semantic full" if source == "semantic" else "lexical full",
            "details":  chunks_info  # utile pour debug / explainabilité
            # "details": {f"{source}" : chunks_info}  # utile pour debug / explainabilité
        })

    # 5. Tri décroissant
    aggregated_results = sorted(aggregated_results, key=lambda x: x["profil_score"], reverse=True)
    for rank, profil in enumerate(aggregated_results, start=1):
        profil["ranking_retrieve"] = int(rank)

    return aggregated_results


#-------------------------------------------------------------------------------------------------------------
# "hybrid_search" : Fonction pour la recherche hybride
#-------------------------------------------------------------------------------------------------------------

def hybrid_search(input_chunk_retrieval_lexical : str | list[dict] | None = None ,
                  input_chunk_retrieval_semantic : str | list[dict] | None = None,
                  source : str = "hybrid",
                  agreg_weights = {"skills": 0.4,
                                    "experiences": 0.3,
                                    "business_domain": 0.1,
                                    "education": 0.1,
                                    "profile": 0.05,
                                    "languages":0.05},
                   weight_semantic = 0.6) -> list[dict] :
    """
    Définition de la recherche hybride en combinant les résultats lexicaux et sémantiques
    Etape 1 : normalisation des scores lexicaux
    Etape 2 : Agrégation des scores par profil pour chaque type de recherche en pondérant par section chunkée
    Etape 3 : Fusion des scores lexicaux et sémantiques par profil selon un poids défini
    
    Args:
        search_result_lexical: liste de documents (chunks) issus de la recherche lexicale
        search_result_semantique: liste de documents (chunks) issus de la recherche semantique
        model: nom du modèle utilisé, utile pour l'export json
        source: source de la recherche, utile pour l'export json
        agreg_weights: dictionnaire des poids par section chunkée pour l'étape 2
        weight_semantic: poids du score sémantique dans la fusion finale (étape 3)
    
    Returns:
        Liste de profils avec score final pondéré + détail des contributions par type de recherche.
    """
    #0 Traitement du input : lecture des json si besoin
    if isinstance(input_chunk_retrieval_lexical,str) and input_chunk_retrieval_lexical.endswith(".json"):
        input_lexical = lecture_json(input_chunk_retrieval_lexical)
    else :
        input_lexical = input_chunk_retrieval_lexical

    if isinstance(input_chunk_retrieval_semantic,str) and input_chunk_retrieval_semantic.endswith(".json"):
        input_semantic = lecture_json(input_chunk_retrieval_semantic)
    else :
        input_semantic = input_chunk_retrieval_semantic

    #2 calcul des scores par profil sur une base pondérée des sections chunkés

    lexical_by_profil = score_by_profil(source = "lexical", input_chunk_retrieval = input_lexical, score_name_input = "lexical_score_normalized", LISTE_POIDS = agreg_weights)
    semantique_by_profil = score_by_profil(source = "semantic", input_chunk_retrieval = input_semantic, score_name_input ="semantic_score", LISTE_POIDS = agreg_weights)


    #3 CALCUL HYBRIDE : Fusion des scores lexicaux et sémantiques par profil

    # Indexation par profil_id des résultats de chaque recherche
    lexical_index = {p["profil_id"]: p for p in lexical_by_profil}
    semantic_index = {p["profil_id"]: p for p in semantique_by_profil}

    #Groupement des profils des 2 recherches
    all_profil_ids = set(lexical_index.keys()).union(set(semantic_index.keys()))

    hybrid_results = []

    for profil_id in all_profil_ids:
        lexical_data = lexical_index.get(profil_id, {})
        semantic_data = semantic_index.get(profil_id, {})

        lexical_score = lexical_data.get("profil_score", 0) 
        semantic_score = semantic_data.get("profil_score", 0) 

        #Calcul du score hybride et définition du type de scoring

        if lexical_score == 0:
            hybrid_score = semantic_score
            scoring_mode = "semantic only"
        elif semantic_score == 0 :
            hybrid_score = lexical_score
            scoring_mode = "lexical only"
        else :
            hybrid_score = (1 - weight_semantic) * lexical_score + weight_semantic * semantic_score
            scoring_mode = "hybrid full"

        hybrid_results.append({
            "search_source": source,
            "profil_id": profil_id,
            "profil_score": hybrid_score,
            "scoring_mode": scoring_mode,
            "scores" : {
                "lexical" : lexical_score,
                "semantic" : semantic_score
            },
            "details": {
                "lexical": lexical_data.get("details", []),
                "semantic": semantic_data.get("details", [])
            }
        
        })

    #Trie des résultats hybrides par score décroissant
    hybrid_results.sort(key=lambda x: x["profil_score"], reverse=True)
    for rank, profil in enumerate(hybrid_results, start=1):
        profil["ranking_retrieve"] = int(rank)
    
    # export_json( input = hybrid_results, name_json="result_by_profil",source = source, model = model)

    
    # Pour stats des résultats hybrides
    distinct_ids = set(doc["profil_id"] for doc in hybrid_results)

    nb_hybrid_full = sum(1 for item in hybrid_results if item.get("scoring_mode") == "hybrid full")
    nb_lexical_only = sum(1 for item in hybrid_results if item.get("scoring_mode") == "lexical only")
    nb_semantic_only = sum(1 for item in hybrid_results if item.get("scoring_mode") == "semantic only")

    print(f"\nRésultats recherche hybride : \n{len(distinct_ids)} profils distincts, \ndont {nb_hybrid_full} en 'hybrid full', {nb_lexical_only} en 'lexical only', {nb_semantic_only} en 'semantic only'.")
    
    return  hybrid_results


#-------------------------------------------------------------------------------------------------------------
# "search mode" : Fonction pour lancer la recherche selon le mode choisi
#-------------------------------------------------------------------------------------------------------------

def search_mode(type_search : str = None, #"lexical", "semantic", "hybrid"
                filter_profil : list[str] | None = None,  # mettre ici liste_id_filtre  si on veut filtrer
                coll_embedding : str = None,
                mission_text : str = None, mission_embedding = None,
                k_retrieve : int = 40, threshold : float = 0.7,
                AGREG_WEIGHTS = None,
                weight_semantic : float = 0.6,
                folder_json : str = None,model : str = None) -> list[dict] :
    """
    Sélection de la fonction de recherche selon le mode choisi parmi les modes : "lexical", "semantic", "hybrid"
    
    Args:
        type_search: type de recherche ("lexical", "semantic", "hybrid")
        filter_profil: liste de profil_id à inclure dans la recherche si on veut filtrer
        coll_embedding: collection MongoDB contenant les embeddings des chunks
        mission_text: texte de la mission (question utilisateur)
        mission_embedding: embedding de la mission (question utilisateur)
        k_retrieve: nombre de résultats à retourner
        threshold: seuil minimal de score pour filtrer les résultats
        agreg_weights: dictionnaire des poids par section chunkée pour l'agrégation des scores par profil
        weight_semantic: poids du score sémantique dans la fusion finale pour la recherche hybride
        model: nom du modèle utilisé, utile pour l'export json
    
    Returns:
        Retourne les Resultats de la recherche par profil
        Export en json des resultats de la recherche par chunk
        Export en json des resultats de la recherche par profil

    """
    if type_search == "lexical":
        chunk_retrieval = search_lexical(coll_embedding, mission_text,
                                      filter_profil=filter_profil ,  # mettre ici liste_id_filtre  si on veut filtrer
                                      k_text= k_retrieve,
                                      lexical_threshold = threshold)
        export_json(input = chunk_retrieval,
            folder_json=folder_json,name_json="01_retrieval_by_chunk_",source = type_search, model  = model)
                  
        profil_retrieval = score_by_profil(source = type_search, 
                                 input_chunk_retrieval = chunk_retrieval, 
                                 score_name_input = "lexical_score_normalized", 
                                 LISTE_POIDS = AGREG_WEIGHTS)
        
        export_json(input = profil_retrieval,
            folder_json=folder_json,name_json="02_retrieval_by_profil_",source = type_search, model  = model)
       
    
    elif type_search == "semantic":
        chunk_retrieval = search_semantique(coll_embedding, mission_embedding,
                                          filter_profil = filter_profil ,  
                                          k_vector  =k_retrieve, num_candidates = k_retrieve * 10,
                                          semantic_threshold = threshold)
        export_json(input = chunk_retrieval,
            folder_json = folder_json, name_json="01_retrieval_by_chunk_",source = type_search, model  = model)
        
        profil_retrieval = score_by_profil(source = type_search,
                                  input_chunk_retrieval = chunk_retrieval,
                                  score_name_input ="semantic_score", 
                                  LISTE_POIDS = AGREG_WEIGHTS)

        export_json(input = profil_retrieval,
            folder_json=folder_json,name_json="02_retrieval_by_profil_",source = type_search, model  = model)
        
    
    elif type_search == "hybrid":
        chunk_retrieval_lexical = search_lexical(coll_embedding, mission_text,
                                      filter_profil=filter_profil ,  # mettre ici liste_id_filtre  si on veut filtrer
                                      k_text= k_retrieve,
                                      lexical_threshold = threshold)
        export_json(input = chunk_retrieval_lexical,
            folder_json=folder_json,name_json="01_retrieval_by_chunkLexical_",source = type_search, model  = model)
        
        chunk_retrieval_semantic = search_semantique(coll_embedding, mission_embedding,
                                          filter_profil = filter_profil ,  
                                          k_vector = k_retrieve, num_candidates = k_retrieve * 10,
                                          semantic_threshold = threshold)
        export_json(input = chunk_retrieval_semantic,
            folder_json=folder_json,name_json="01_retrieval_by_chunkSemantic_",source = type_search, model  = model)            

        profil_retrieval = hybrid_search(input_chunk_retrieval_lexical = chunk_retrieval_lexical,
                                         input_chunk_retrieval_semantic = chunk_retrieval_semantic, 
                                         source = type_search, 
                                         agreg_weights =AGREG_WEIGHTS, weight_semantic = weight_semantic)
        export_json(input = profil_retrieval,
            folder_json=folder_json,name_json="02_retrieval_by_profil_",source = type_search, model  = model)
        
    
    else:
        raise ValueError(f"Type de recherche inconnu : {type_search}")
    
    return profil_retrieval


