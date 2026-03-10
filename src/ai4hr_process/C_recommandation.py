#------------------------------------------------------------------------
# EXPLICATION SCRIPT : 02_recommandation.py
#------------------------------------------------------------------------
'''
Ce script a pour objectif de fournir les recommandations de profil pour une mission donnée

Pipeline global :
    Recherche selon 3 modes possibles : lexicale, sémantique, hybride
        --> pour chaque mode restitution des scores par chunk, puis par profil    
    Pre-process des résultats de recherche pour le re-ranking
        --> création d'un dataset de préparation au re-ranking
    RE-RANKING avec un modèle LLM
        ---> restitution des scores par profil sur deux modes : LLM pur, LLM + retrieval


Etapes du script :
    1. Connexion à la base de données MongoDB.  
    2. Lecture du dataset JSON contenant les profils des consultants.
    3. Découpage des profils en chunks adaptés pour le modèle d'embedding.
    4. Génération des embeddings pour chaque chunk à l'aide du modèle Qwen3-Embedding-0.6B.
    5. Insertion des chunks avec embeddings dans une collection MongoDB dédiée.
    6. Insertion des métadonnées des profils dans une autre collection MongoDB.
    7. Création des index nécessaires pour optimiser les recherches lexicale et sémantique.
    8. Mesure et affichage du temps d'exécution pour chaque étape et pour le script complet.

En sortie :
    Export en json des resultats de la recherche par chunk (*1)
    Export en json des resultats de la recherche par profil (*1)
    Export en json du dataset de preparation au re-ranking	(*1)
    Export en json des resultats du re-ranking par profil (*2 : un pur LLM, un combiné LLM - retrieval)

'''
#------------------------------------------------------------------------

import time
from datetime import timedelta

# Timer total
start_total = time.perf_counter()

from ai4hr_process.utils.mongo_utils import get_database
from ai4hr_process.utils.index_filtres_utils import get_filtered_id
from ai4hr_process.utils.search_utils import embedding_user, search_mode
from ai4hr_process.utils.rerank_utils import prepare_data_reranking, rerank_profiles_with_llm_OpenAI

import os
from dotenv import load_dotenv

from openai import AzureOpenAI

load_dotenv()


#------------------------------------------------------------------------------------------------------------
# "Recommand" : Fonction pour la pipeline complète de recommandation
#------------------------------------------------------------------------------------------------------------

def recommand(EMBEDDING_MODEL : str = None, COLL_EMBEDDING = None, COLL_META = None, CLIENT = None,
              type_search : str = None, filter_profil : list = [],
              mission_text : str = None,
              lim_profil : int = 15,
              k_retrieve : int = 40, threshold : float = 0.7,
              agreg_weights : dict = None, weight_semantic : float = 0.6,
              text_rerank : str = 'concat', # 'summary' ou 'n'importe autre nom' pour le texte à fournir au LLM
              model_LLM : str ="gpt-4o-mini", weight_score_LLM: float = 0.5, weight_rank_LLM : float = 0.2,
              folder_json_final : str = None,model : str = None): 
    
    """
    Recommandation selon le mode de recherche parmi les modes : "lexical", "semantic", "hybrid"
    
    Args:
        type_search: type de recherche ("lexical", "semantic", "hybrid")
        filter_profil: liste de profil_id à inclure dans la recherche si on veut filtrer
        mission_text: texte de la mission (question utilisateur)
        k_retrieve: nombre de résultats à retourner issu de la recherche (retrieval)
        threshold: seuil minimal de score pour filtrer les résultats
        agreg_weights: dictionnaire des poids par section chunkée pour l'agrégation des scores par profil
        weight_semantic: poids du score sémantique dans la fusion finale pour la recherche hybride
        text_rerank: nom du champ texte à utiliser pour le re-ranking ('summary' ou 'n'importe autre nom')
        model_LLM: modèle LLM utilisé pour le re-ranking
        model: nom du modèle d'embedding utilisé, utile pour l'export json
    
    Returns:
        Export en json des resultats de la recherche par chunk (*1)
        Export en json des resultats de la recherche par profil (*1)
        Export en json du dataset de preparation au re-ranking	(*1)
        Export en json des resultats du re-ranking par profil (*2 : un pur LLM, un combiné LLM - retrieval)

    """

    if filter_profil :
        print("--------------------------------------------------")
        print(f"Nombre de profils après application des filtres: {len(filter_profil)}")
    else :
        print("--------------------------------------------------")
        print("Aucun filtre appliqué sur les profils.")


    # Embedding de la requête utilisateur
    start_embedding_user = time.perf_counter()
    mission_embedding = embedding_user(mission_text, embedding_model = EMBEDDING_MODEL)
    end_embedding_user = time.perf_counter()
       
    # Recherche    
    start_retrieve = time.perf_counter()
    retrieve = search_mode(type_search = type_search, #"lexical", "semantic", "hybrid"
                           filter_profil = filter_profil,  # mettre ici liste_id_filtre  si on veut filtrer
                           coll_embedding = COLL_EMBEDDING,
                           mission_text = mission_text, mission_embedding = mission_embedding,
                           k_retrieve  = k_retrieve, threshold = threshold,
                           AGREG_WEIGHTS = agreg_weights,
                           weight_semantic = weight_semantic,
                           folder_json = folder_json_final, model = model)
    end_retrieve = time.perf_counter()

    if not retrieve:
        print("--------------------------------------------------")
        print("Aucun profil pertinent trouve apres l'etape de retrieval.")
        print("Le re-ranking LLM est ignore car la shortlist est vide.")
        return []


    # PRE PROCESSING POUR RE RANKING
    dataset_rerank = prepare_data_reranking(input_result_search = retrieve, coll_profil = COLL_META,
                                            lim_profil = lim_profil,  # limiter le nombre de profils à re-ranker pour test
                                            text_rerank = text_rerank,
                                            folder_json = folder_json_final, name_json="dataset_rerank", source = type_search, model  = model)


    # RE RANKING LLM
    start_ranking = time.perf_counter()
    result_reco_LLM = rerank_profiles_with_llm_OpenAI(input_rerank = dataset_rerank, 
                                    mission_description = mission_text,
                                    coll_profil = COLL_META,
                                    client = CLIENT, model_LLM = model_LLM, weight_score_LLM = weight_score_LLM, weight_rank_LLM = weight_rank_LLM,
                                    folder_json = folder_json_final,name_json="03_reco_LLM", source = type_search, model  = model)
    
    # !!! ajouter ici un seuil pour les résultats finaux à retenir !!!

    end_ranking = time.perf_counter()

    print("--------------------------------------------------")
    print(f"\nRecommandation avec la recherche em mode '{type_search}' et modèle re-ranking {model_LLM} terminée.") 
    print(f"Nombre de profils recommandés : {len(dataset_rerank)}")
    print(f"Les résultats de la recommandation ont été exportés dans le répertoire {folder_json_final} ")
    print("--------------------------------------------------")
    print("Les temps de traitement sont les suivants :")
    print(f" - Temps embedding requête utilisateur : {timedelta(seconds = end_embedding_user - start_embedding_user)}")
    print(f" - Temps recherche {type_search} : {timedelta(seconds = end_retrieve - start_retrieve)}")
    print(f" - Temps re-ranking avec {model_LLM} : {timedelta(seconds = end_ranking - start_ranking)}\n")

    return  result_reco_LLM

#--------------------------------------------------
#Lancement
#--------------------------------------------------

def main():
    #------------------------------------------------------------------------------------------------------------
    # CONFIGURATION
    #------------------------------------------------------------------------------------------------------------

    MISSION_TEXT = "satellite/Spatial/AIT"

    #Filtre User
    # liste_id_filtre = get_filtered_id(COLL_META, year_experience = 3, schools= [],skills=[])


    #N !!! NB : Mettre "lexical", "semantic", ou "hybrid" pour type_search
    NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN"
    EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
    AGREG_WEIGHTS = {"skills": 0.4,
                    "experiences": 0.3,
                    "business_domain": 0.1,
                    "education": 0.1,
                    "profile": 0.05,
                    "languages":0.05}

    # Initialize MongoDB collections
    db = get_database()
    COLL_EMBEDDING = db[NAME_COLLECTION_EMBEDDING]   #collection MongoDB contenant les embeddings des chunks
    COLL_META = db["profil_meta"]

    # Initialisation du client OpenAI
    CLIENT = AzureOpenAI(
        api_version="2024-02-01",
        api_key=os.getenv("API_KEY"),
        azure_endpoint=os.getenv("AZURE_ENDPOINT")
    )

    #Lancement

    recommand(EMBEDDING_MODEL= EMBEDDING_MODEL, COLL_EMBEDDING = COLL_EMBEDDING, COLL_META = COLL_META, CLIENT = CLIENT,
              type_search = 'hybrid', filter_profil = [],    
              mission_text = MISSION_TEXT,
              lim_profil = 10,                
              k_retrieve = 40, threshold = 0.7,
              agreg_weights = AGREG_WEIGHTS, weight_semantic = 0.6,
              model_LLM ="gpt-4o-mini", weight_rerank = 0.7,
              model ='Qwen')

    end_total = time.perf_counter()
    print(f" - Temps TOTAL du script : {timedelta(seconds = end_total - start_total)}\n")


if __name__ == '__main__' :
    main()
