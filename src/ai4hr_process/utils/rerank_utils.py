
from ai4hr_process.utils.global_utils import export_json, lecture_json,lecture_txt
import json
import re
from typing import List, Dict,Tuple
from datetime import datetime
import os
from dotenv import load_dotenv

from openai import AzureOpenAI

load_dotenv()



#-------------------------------------------------------------------------------------------------------------
# "prepare_data_reranking" : Fonction pour pre-processer les données avant re-ranking
#-------------------------------------------------------------------------------------------------------------

# Constitution d'une liste de données pour le re-ranking
    # On calcule pour chaque profil :
        # le nombre total de chunks pour ce profil
        # la taille totale des chunk_text (en caractères)
        # la concaténation des chunk_text
        # on ajoute des infos supplémentaires au chunk text : titre, nb d'années, fonctions occupées


def prepare_data_reranking(input_result_search: str | list[dict] | None = None, coll_profil : str = None, 
                           text_rerank : str = 'summary',
                           lim_profil : int = 15,
                           folder_json : str ="dataset",name_json : str ="dataset_rerank", source : str = None, model  : str ="Qwen"):
    """
    Préparation des données pour le re -ranking
    
    Args:
        input_result_search : fichier des résultats (chemin avec .json ou fichier) par profil de la recherche vectorielle / semantique / hybride
        coll_profil: collection MongoDB des métadonnées des profils pour ajouter des informations supplémentaires pour le text du ranking
        source: source de la recherche ("lexical", "semantic", "hybrid"), utile pour exporter en json le dataset du reranking
        model : modèle utilisé pour la recherche ("Qwen", "Claude", etc.), utile pour exporter en json le dataset du reranking
    
    Returns:
        Liste de profils avec synthèse des chunks  + informations supplémentaires pour le re-ranking
        Création d'un json exportant cette liste pour le re-ranking
    """
    if isinstance(input_result_search,str) and input_result_search.endswith(".json"):
        result_profil = lecture_json(input_result_search)
    else :
        result_profil = input_result_search

    if len(result_profil) > lim_profil :
        result_profil = result_profil[:lim_profil]  # Limite à X profils pour le re-ranking
    else :
        result_profil = result_profil

    list_reranking = []

    for profil in result_profil:  
        profil_id = profil["profil_id"]
        details = profil["details"]
        score = profil["profil_score"]
        search_source = profil["search_source"]

        # Nombre total de chunks pour ce profil
        if search_source == "hybrid":
             nb_chunks = sum(len(chunks) for chunks in details.values())
        else:
             nb_chunks = len(details)
        
        # Déduplication  pour la concaténation : on concatène chaque chunk_text une seule fois
        unique_chunks = dict()  # préserve l’ordre d’apparition

        #Traitement spécifique car structure données différente pour recherche hybride
        if search_source == "hybrid":
            for chunks in details.values():
                for chunk in chunks:
                    chunk_text = chunk.get("chunk_text")
                    if chunk_text and chunk_text not in unique_chunks:
                        unique_chunks[chunk_text] = None
        else:
            for chunk in details:
                chunk_text = chunk.get("chunk_text")
                if chunk_text and chunk_text not in unique_chunks:
                    unique_chunks[chunk_text] = None

        # Concaténation des chunk_text uniques
        chunk_text_concat = " / ".join(unique_chunks.keys())

        # Ajout informations sur le profil
        profil_meta = coll_profil.find_one({"profil_id": profil["profil_id"]}) or {}
        titre = profil_meta.get('title', 'N/A')
        annees_experience = profil_meta.get('nb_year_experiences', 'N/A')
        postes = profil_meta.get('fonction', 'N/A')
        summary = profil_meta.get('summary', 'N/A')

        #condition pour le text final à fournir au LLM
        if text_rerank == 'summary':
            chunk_text_final = f"[Profil]: {summary} | [Contenu]: {chunk_text_concat}"
        else :
            chunk_text_final = f"[Titre]: {titre} | [Années d'expérience]: {annees_experience} | [Fonctions occupées]: {postes} || [Contenu]: {chunk_text_concat}"


        # Taille totale des chunk_text uniques
        chunk_text_size = sum(len(text) for text in unique_chunks.keys())

        # Constitution de la liste pour re-ranking
        list_reranking.append({
            "search_source": profil.get("search_source", "unknown"),
            "profil_id": profil_id,
            "retrieve_score": score,
            "ranking_retrieve" : profil.get('ranking_retrieve', 0),
            "scoring_method": profil.get('scoring_mode', "N/A"),
            "nb_chunks": nb_chunks,
            "chunk_text_size": chunk_text_size,
            "chunk_text_concat": chunk_text_concat,
            "text_final_size": len(chunk_text_final),
            "text_final": chunk_text_final
        })

    #Trie des résultats par score Retrieve décroissant
    list_reranking.sort(key=lambda x: x["retrieve_score"], reverse=True)

    export_json(input = list_reranking ,
            folder_json=folder_json,name_json=name_json, source = source, model  = model)  

    return list_reranking


#-------------------------------------------------------------------------------------------------------------
# "prompt" : Fonction pour définir le prompt pour le re-ranking des profils
#-------------------------------------------------------------------------------------------------------------

def prompt(fic_system_prompt : str = None, 
           fic_user_prompt : str = None,
           mission_description : str = None,
           input_profil : list = None ) -> Tuple[str, str]:
    """
    Définition du prompt pour le re-ranking des profils sur la base de fichiers txt de template de prompt.
    
    Args:
        fic_system_prompt : nom du fichier txt contenant le prompt système
        fic_user_prompt : nom du fichier txt contenant le prompt utilisateur
        mission_description : description de la mission recherchée
        input_profil : liste des profils à re-ranker (issu du tmt de préparation des données pour le re-ranking)
    
    Returns:
        2 prompts : un prompt système et un prompt utilisateur
    """
    
    # Prompt système
    system_prompt = ( (lecture_txt(f"prompts/{fic_system_prompt}")))

    # Prompt utilisateur
    #1-le template du prompt utilisateur
    user_prompt_template = (lecture_txt(f"prompts/{fic_user_prompt}"))

    #2- Remplissage de la variable profils_section
    profils_section = ""
    for profile in input_profil:
            profils_section += f""" 
            - profil_id: {profile["profil_id"]}
             texte_profil: \"\"\"{profile["text_final"]}\"\"\"
                    """

    #3- Remplissage de la variable nb_profils
    nb_profils = len(input_profil) 

    #4- Remplissage du prompt utilisateur avec les variables
    user_prompt = user_prompt_template.format(
        mission_description = mission_description,
        nb_profils = nb_profils,
        profils_section = profils_section
    )
    
    return system_prompt, user_prompt


#-------------------------------------------------------------------------------------------------------------
# "clean_response_reranking" : Fonction pour nettoyer la réponse brute du LLM des hallucinations du LLM
#-------------------------------------------------------------------------------------------------------------

def clean_response_reranking(
    rankings: List[Dict],
    valid_profil_ids: set,
    score_min: float = 0.0,
    score_max: float = 100.0,
) -> Tuple[List[Dict], Dict]:
    """
    Nettoyage robuste de la sortie LLM de ranking.
    
    Returns:
        cleaned_rankings: liste propre et exploitable
        audit: métriques de qualité / hallucinations détectées
    """

    seen_ids = set()
    cleaned = []
    audit = {
        "invalid_ids": [],
        "duplicate_ids": [],
        "out_of_range_scores": [],
        "missing_profiles": [],
        "initial_count": len(rankings),
    }

    for profil in rankings:
        pid = profil.get("profil_id")
        score = profil.get("score")

        # ID absent ou invalide
        if pid not in valid_profil_ids:
            audit["invalid_ids"].append(pid)
            continue

        # Doublon
        if pid in seen_ids:
            audit["duplicate_ids"].append(pid)
            continue
        seen_ids.add(pid)

        # Score invalide
        try:
            score = float(score)
        except (TypeError, ValueError):
            score = score_min
            audit["out_of_range_scores"].append(pid)

        if score < score_min or score > score_max:
            audit["out_of_range_scores"].append(pid)
            score = min(max(score, score_min), score_max)

        profil_clean = profil.copy()
        profil_clean["score"] = score

        cleaned.append(profil_clean)

    # Détection omissions
    returned_ids = {p["profil_id"] for p in cleaned}
    audit["missing_profiles"] = sorted(valid_profil_ids - returned_ids)
    audit["final_count"] = len(cleaned)

    return cleaned, audit


#-------------------------------------------------------------------------------------------------------------
# "reranking_LLM_ranker" : Fonction pour ranker les profils via un LLM
#-------------------------------------------------------------------------------------------------------------


def rerank_profiles_with_llm_OpenAI(
    input_rerank: str | List[Dict] | None = None,
    mission_description: str = None,  coll_profil=None,
    client=None, model_LLM: str = "gpt-4o-mini", weight_score_LLM: float = 0.5,weight_rank_LLM : float = 0.2,
    folder_json: str = None, name_json: str = None, source: str = None, model: str = None
) -> List[Dict]:
    """
    Re-rank les profils en utilisant un LLM pour évaluer la pertinence.
    
    Args:
        input_rerank: Liste des profils avec le text à re-ranker 
        mission_description: Description de la mission recherchée
        coll_profil : collection MongoDB des métadonnées des profils pour récupérer des informations supplémentaires
        client : identification du client OpenAI
        model_LLM: Modèle OpenAI à utiliser
        weight_score_LLM: Poids à donner au score de re-ranking LLM dans le score combiné final (entre 0 et 1)
        weight_rank_LLM: Poids à donner au ranking LLM dans le score combiné final (entre 0 et 1)
        folder_json : dossier pour l'export du json des résultats
        name_json : nom du fichier pour l'export du json des résultats
        model : nom abrégé du modèle d'embedding pour l'export du json des résultats

    Returns:
        Liste des profils re-rankés avec scores LLM et combinés.
    """

    # --------------------------------------------------
    # 0. Chargement input
    # --------------------------------------------------
    if isinstance(input_rerank, str) and input_rerank.endswith(".json"):
        input_profil = lecture_json(input_rerank)
    else:
        input_profil = input_rerank or []

    if not input_profil:
        raise ValueError("input_rerank est vide ou invalide")

    # IDs valides issus du retrieval
    valid_profil_ids = {p["profil_id"] for p in input_profil}

    # --------------------------------------------------
    # 1. Construction du prompt
    # --------------------------------------------------
    system_prompt, user_prompt = prompt(fic_system_prompt="system_prompt.txt",
                                        fic_user_prompt="user_prompt.txt",
                                        mission_description=mission_description,
                                        input_profil=input_profil  )

    # --------------------------------------------------
    # 2. Appel LLM
    # --------------------------------------------------
    response = client.chat.completions.create(
        model=model_LLM,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )

    # --------------------------------------------------
    # 3. Parsing robuste sortie LLM
    # --------------------------------------------------
    raw_content = response.choices[0].message.content

    debug_llm = f"debug/liste_LLM_brute/reponse_brute_LLM_{source}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    try:
        os.makedirs(os.path.dirname(debug_llm), exist_ok=True)
        with open(debug_llm, "w", encoding="utf-8") as f:
            f.write(raw_content)
    except Exception as e:
        print(f"Warning: Could not write debug file {debug_llm}: {e}")

    match = re.search(r"\{.*\}", raw_content, re.DOTALL)
    if not match:
        raise ValueError("Aucun objet JSON détecté dans la sortie LLM")

    try:
        llm_output = json.loads(match.group(0))
        rankings_brut = llm_output.get("rankings", [])
    except json.JSONDecodeError as e:
        raise ValueError("Erreur parsing JSON LLM") from e

    # --------------------------------------------------
    # 4. Nettoyage LLM (anti-hallucinations)
    # --------------------------------------------------
    rankings, audit_llm = clean_response_reranking(rankings=rankings_brut, valid_profil_ids=valid_profil_ids )

    # Export audit si anomalies détectées
    if (audit_llm["invalid_ids"] or audit_llm["duplicate_ids"] or audit_llm["missing_profiles"] ):
        ano_LLM = f"debug/audit_llm_ranking_{source}_{model}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"      
        try:
            os.makedirs(os.path.dirname(ano_LLM), exist_ok=True)
            with open(ano_LLM, "w", encoding="utf-8") as f:
                json.dump(audit_llm, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Warning: Could not write debug file {ano_LLM}: {e}")



    # --------------------------------------------------
    # 5. Construction des résultats finaux
    # --------------------------------------------------
    list_rerank = []

    for profil in rankings:
        profil_id = profil["profil_id"]

        # Métadonnées MongoDB
        meta = coll_profil.find_one({"profil_id": profil_id}) or {}

        # Détails retrieval
        # On récupère le dictionnaire details correspondant à l'id profil
        details = next((d for d in input_profil if d["profil_id"] == profil_id), None)

        #Calcul d'un score combiné entre le re-rank et le search
        retrieve_score = details.get("retrieve_score", 0.0) if details else 0.0
        combined_score = ( weight_score_LLM * (profil["score"] / 100.0) + (1 - weight_score_LLM) * retrieve_score )

        # Selection des détails à inclure dans la partie "details" par suppression des clés non souhaitées
        #on garde toutes les infos de détails sauf celles listés dans supp
        if details:
            details_clean = details.copy()
            for supp in ("profil_id", "retrieve_score","chunk_text_size","ranking_retrieve","search_source","scoring_method"):
                details_clean.pop(supp, None)
        
        # Construction résultats finaux du re ranking
        result_record = {
            "mission": mission_description,
            "profil_id": profil_id,
            "name": meta.get("name", "N/A"),
            "llm_score": profil["score"] / 100.0,
            "combined_score": combined_score,
            "retrieve_score": retrieve_score,
            "ranking_retrieve": details.get("ranking_retrieve") if details else None,
            "llm_justification": profil.get("justification", ""),
            "summary_profil": meta.get("summary", "N/A"),
            "synth_profil": meta.get("synth_profil", "N/A"),
            "search_source": details.get("search_source") if details else None,
            "scoring_method": details.get("scoring_method") if details else None,
            "details": details_clean,
        }
        
        # Include all other metadata fields
        for key, value in meta.items():
            if key not in result_record and key != "_id":
                result_record[key] = value
                
        list_rerank.append(result_record)

    # --------------------------------------------------
    # 6. Tri et ajout des rankings finaux
    # --------------------------------------------------
    list_rerank_LLM_only = sorted(list_rerank, key=lambda x: x["llm_score"], reverse=True)
    list_rerank_LLM_combined = sorted(  list_rerank, key=lambda x: x["combined_score"], reverse=True )

    # Ajout du ranking final pour chaque type de re-ranking
    for idx, profil in enumerate(list_rerank_LLM_only, start=1):
        profil["ranking_LLM_only"] = idx

    for idx, profil in enumerate(list_rerank_LLM_combined, start=1):
        profil["ranking_LLM_combined"] = idx
        
    #Liste finale du reranking avec toutes les infos (LLM only et LLM combined)
    list_rerank_LLM = list_rerank_LLM_only.copy()

    # ajout d'un score final combinant le score du retrieve, le score LLM et le ranking final
    for profil in list_rerank_LLM:
        profil['ranking_LLM_norm'] = 1 - (profil['ranking_LLM_only'] - 1) / (len(list_rerank_LLM)) if len(list_rerank_LLM) > 1 else 0.0
        profil["final_score"] = ( weight_score_LLM * profil["llm_score"] + weight_rank_LLM * profil['ranking_LLM_norm'] +
                                  (1 - weight_score_LLM - weight_rank_LLM) * profil["retrieve_score"] )

    # --------------------------------------------------
    # 7. Export final
    # --------------------------------------------------
    export_json(input=list_rerank_LLM,
                folder_json=folder_json,name_json=name_json,source=source,model=model )

    return list_rerank_LLM

