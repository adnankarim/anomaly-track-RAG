




import time
from datetime import timedelta
# Timer total
start_total = time.perf_counter()
start_import = time.perf_counter()

import os
import pandas as pd
from dotenv import load_dotenv
from openai import AzureOpenAI
load_dotenv()

# Timer total
start_total = time.perf_counter()

from ai4hr_process.utils.mongo_utils import get_database
from ai4hr_process.utils.index_filtres_utils import get_filtered_id

from ai4hr_process.B_collection import collections
from ai4hr_process.C_recommandation import recommand
end_import = time.perf_counter()

# #CONFIGURATION
# MISSION_TEXT1 = "satellite/Spatial/AIT"
# MISSION_TEXT2 = "Mission d’ingénierie AIT appliquée à un système satellite spatial"
# MISSION_TEXT3 = "robot/ros/ros2/IoT/robotics"
# MISSION_TEXT4 = "Développement et intégration de logiciels robotiques basés sur ROS/ROS2 pour des robots connectés (IoT)"
# MISSION_TEXT5 = "Python, Machine Learning, Finance, Power BI"
# MISSION_TEXT6 = "Mission en finance alliant Python, Machine Learning et visualisation des données sous Power BI"


# MISSIONS = [MISSION_TEXT1, MISSION_TEXT2, MISSION_TEXT3, MISSION_TEXT4, MISSION_TEXT5, MISSION_TEXT6]

# # TYPE_SEARCH = "semantic"  # "lexical", "semantic", "hybrid"

# # NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN"
# # EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
# EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
# NAME_COLLECTION_EMBEDDING = "profil_embedding_MINILM"

# AGREG_WEIGHTS = {"skills": 0.4,
#                 "experiences": 0.3,
#                 "business_domain": 0.1,
#                 "education": 0.1,
#                 "profile": 0.05,
#                 "languages":0.05}

# MODEL = "MiniLM" # "Qwen"

# # Initialize MongoDB collections
# db = get_database()
# COLL_EMBEDDING = db[NAME_COLLECTION_EMBEDDING]   #collection MongoDB contenant les embeddings des chunks
# COLL_META = db["profil_meta"]

# # Initialisation du client OpenAI
# CLIENT = AzureOpenAI(
#     api_version="2024-02-01",
#     api_key=os.getenv("API_KEY"),
#     azure_endpoint=os.getenv("AZURE_ENDPOINT")
# )

# #Filtre User
# liste_id_filtre = get_filtered_id(COLL_META, year_experience = 3, schools= [],skills=[])



def lct_recommandation_multi_search( mission_text : str = None,
                        EMBEDDING_MODEL : str = None, COLL_EMBEDDING = None, COLL_META = None, CLIENT = None,
                        k_retrieve : int = 40, threshold : float = 0.7,
                        agreg_weights : dict = None, weight_semantic : float = 0.6,
                        text_rerank : str = 'concat', # 'summary' ou 'n'importe autre nom' pour le texte à fournir au LLM,sert aussi à nommer le fichier final
                        lim_profil : int = 15,
                        model_LLM : str ="gpt-4o-mini", weight_score_LLM: float = 0.5,weight_rank_LLM : float = 0.2,
                        folder_json_multi : str ="result_multi_missions",
                        folder_json_single : str ="result_single_mission",
                        model : str = 'Qwen' ):
    
    folder_json_multi = f"{folder_json_multi}_{text_rerank}"
    folder_json_single = f"{folder_json_single}_{text_rerank}"


    df_agreg = {}
    for search in ["lexical", "semantic", "hybrid"]:
        print(f"\n--- RECOMMANDATION TYPE : {search.upper()} ---\n")
        if len(mission_text) > 1 :   
            for idx, mission in enumerate(mission_text,start=1):
                print(f"--- Mission {idx} : {mission} ---\n")
                num_mission = "M" + str(idx)
                model_multi_missions = f"{model}_{num_mission}"
                
                res = recommand(EMBEDDING_MODEL =EMBEDDING_MODEL, COLL_EMBEDDING = COLL_EMBEDDING, COLL_META = COLL_META, CLIENT = CLIENT,
                    type_search = search, filter_profil = [],    
                    mission_text = mission,
                    k_retrieve = k_retrieve, threshold = threshold,
                    agreg_weights = agreg_weights, weight_semantic = weight_semantic,
                    text_rerank= text_rerank,
                    model_LLM = model_LLM, lim_profil = lim_profil, weight_score_LLM = weight_score_LLM,weight_rank_LLM = weight_rank_LLM,
                    folder_json_final = folder_json_multi, 
                    model = model_multi_missions
                    )

                # Création d'un dictionnaire composé des dataframes de chaque résultat
                # La clé est un tuple (mode, id_mission), et la valeur est le contenu du résultat en DataFrame
                df_agreg[(search, num_mission)] = pd.DataFrame(res)

        else :
            res = recommand(EMBEDDING_MODEL =EMBEDDING_MODEL, COLL_EMBEDDING = COLL_EMBEDDING, COLL_META = COLL_META, CLIENT = CLIENT,
                type_search = search, filter_profil = [],    
                mission_text = mission_text,
                k_retrieve = k_retrieve, threshold = threshold,
                agreg_weights = agreg_weights, weight_semantic = weight_semantic,
                text_rerank= text_rerank,
                model_LLM = model_LLM, lim_profil = lim_profil, weight_score_LLM = weight_score_LLM,weight_rank_LLM = weight_rank_LLM,
                folder_json_final = folder_json_single, 
                model  =model )
            
            df_agreg[(search)] = pd.DataFrame(res)

    #Concatenation des Dataframes pour avoir un seul tableau récapitulatif
    df_all = pd.concat(df_agreg.values(), ignore_index=True)

    # Réorganisation des colonnes
    ordre_cols = ['mission','search_source','scoring_method','name','profil_id','llm_justification','final_score','llm_score', 'combined_score',
        'retrieve_score','ranking_retrieve','ranking_LLM_only','ranking_LLM_norm','ranking_LLM_combined', 'summary_profil','details','synth_profil']
    
    df_all = df_all[ordre_cols]

    # Export des données sur Excel
    if len(mission_text) > 1 :   
            df_all.to_excel(f"{folder_json_multi}/04_reco_LLM_multi_mission_{model}_{text_rerank}.xlsx", index=False)
    else :
            df_all.to_excel(f"{folder_json_single}/04_reco_LLM_single_mission_{model}_{text_rerank}.xlsx", index=False)



#------------------------------------------------------------
# LANCEMENT
#------------------------------------------------------------

# lct_recommandation_multi_search( mission_text = MISSIONS,
#                         k_retrieve = 40, threshold = 0.7,
#                         agreg_weights = AGREG_WEIGHTS, weight_semantic = 0.6,
#                         text_rerank = 'concat', # 'summary' ou 'n'importe autre nom' pour le texte à fournir au LLM,sert aussi à nommer le fichier final
#                         lim_profil = 10,
#                         model_LLM ="gpt-4o-mini", weight_score_LLM = 0.5, weight_rank_LLM  = 0.2,
#                         folder_json_multi  ="result_multi_missions",
#                         folder_json_single ="result_single_mission",
#                         model  = MODEL )

# lct_recommandation_multi_search( mission_text = MISSIONS,
#                         k_retrieve = 40, threshold = 0.7,
#                         agreg_weights = AGREG_WEIGHTS, weight_semantic = 0.6,
#                         text_rerank = 'summary', # 'summary' ou 'n'importe autre nom' pour le texte à fournir au LLM,sert aussi à nommer le fichier final
#                         lim_profil = 10,
#                         model_LLM ="gpt-4o-mini", weight_score_LLM = 0.5, weight_rank_LLM  = 0.2,
#                         folder_json_multi  ="result_multi_missions",
#                         folder_json_single ="result_single_mission",
#                         model  = MODEL )

# end_total = time.perf_counter()
# print(f" - Temps TOTAL du script : {timedelta(seconds = end_total - start_total)}\n")
# print(f" - dont Temps des packages : {timedelta(seconds = end_import - start_import)}\n")