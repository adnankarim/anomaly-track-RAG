import time
from datetime import timedelta

from ai4hr_process.D_test_reco import lct_recommandation_multi_search

from ai4hr_process.utils.mongo_utils import get_database

import os
import pandas as pd
from dotenv import load_dotenv

from openai import AzureOpenAI



#****************************************************************************************************
                # LANCEMENT PROGRAMME
#****************************************************************************************************

def main():
    load_dotenv()

    # Timer total
    start_total = time.perf_counter()

    #****************************************************************************************************
                    # CONFIGURATION
    #****************************************************************************************************

    # EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    # NAME_COLLECTION_EMBEDDING = "profil_embedding_MINILM"

    EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"

    # Initialize MongoDB collections
    db = get_database()
    NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN_test"
    COLL_EMBEDDING = db[NAME_COLLECTION_EMBEDDING]   #collection MongoDB contenant les embeddings des chunks
    COLL_META = db["profil_meta"]

    MODEL = "Qwen" # "Qwen MiniLM"

    # Initialisation du client OpenAI
    CLIENT = AzureOpenAI(
        api_version="2024-02-01",
        api_key=os.getenv("API_KEY"),
        azure_endpoint=os.getenv("AZURE_ENDPOINT")
    )

    MODEL_LLM = "gpt-4o-mini"


    #----------------------------------
    #CONFIG POUR RECOMMANDATION
    #----------------------------------

    MISSION_TEXT1 = "satellite/Spatial/AIT"
    MISSION_TEXT2 = "Mission d’ingénierie AIT appliquée à un système satellite spatial"
    MISSION_TEXT3 = "robot/ros/ros2/IoT/robotics"
    MISSION_TEXT4 = "Développement et intégration de logiciels robotiques basés sur ROS/ROS2 pour des robots connectés (IoT)"
    MISSION_TEXT5 = "Python, Machine Learning, Finance, Power BI"
    MISSION_TEXT6 = "Mission en finance alliant Python, Machine Learning et visualisation des données sous Power BI"


    # MISSIONS = [MISSION_TEXT5]
    MISSIONS = [MISSION_TEXT5, MISSION_TEXT6]

    # MISSIONS = [MISSION_TEXT1, MISSION_TEXT2, MISSION_TEXT3, MISSION_TEXT4, MISSION_TEXT5, MISSION_TEXT6]

    #Filtre User
    # liste_id_filtre = get_filtered_id(COLL_META, year_experience = 3, schools= [],skills=[])

    AGREG_WEIGHTS = {"skills": 0.4,
                    "experiences": 0.3,
                    "business_domain": 0.1,
                    "education": 0.1,
                    "profile": 0.05,
                    "languages":0.05}
    
    # ETAPE 3 : RECOMMANDATION sur les 3 types de search (lexical, semantic, hybrid)
    start_recommand = time.perf_counter()
    lct_recommandation_multi_search( mission_text = MISSIONS,
                                    EMBEDDING_MODEL =EMBEDDING_MODEL, COLL_EMBEDDING = COLL_EMBEDDING, COLL_META = COLL_META, CLIENT = CLIENT,
                        k_retrieve = 40, threshold = 0.7,
                        agreg_weights = AGREG_WEIGHTS, weight_semantic = 0.6,
                        text_rerank = 'summary', # 'concat' ou 'n'importe autre nom' pour le texte à fournir au LLM, sert aussi à nommer le fichier final
                        lim_profil = 10,
                        model_LLM =MODEL_LLM, weight_score_LLM = 0.5, weight_rank_LLM  = 0.2,
                        folder_json_multi  ="result/result_multi_missions",
                        folder_json_single ="result/result_single_mission",
                        model  = MODEL )
    end_recommand = time.perf_counter()
    print(f" - Temps TOTAL du script : {timedelta(seconds = end_recommand - start_recommand)}\n")

if __name__ == '__main__' :
    main()
