import time
from datetime import timedelta

from ai4hr_process.A_pre_process import creation_profil
from ai4hr_process.B_collection import collections
from ai4hr_process.D_test_reco import lct_recommandation_multi_search

from ai4hr_process.utils.mongo_utils import get_database

import os
import pandas as pd
from dotenv import load_dotenv

from openai import AzureOpenAI



def main():
    load_dotenv()

    # Timer total
    start_total = time.perf_counter()

    #****************************************************************************************************
                    # CONFIGURATION
    #****************************************************************************************************
    # Initialisation du client OpenAI
    CLIENT = AzureOpenAI(
        api_version="2024-02-01",
        api_key=os.getenv("API_KEY"),
        azure_endpoint=os.getenv("AZURE_ENDPOINT")
    )

    MODEL_LLM = "gpt-4o-mini"

    #----------------------------------
    #CONFIG POUR PRE PROCESS DT
    #----------------------------------

    # INITIALISATION PARAMETRES pour le mercato
    WEEK = 11
    YEAR = 2025

    #----------------------------------
    #CONFIG POUR CREATION COLLECTIONS
    #----------------------------------

    DATASET_FOLDER_JSON = "./data/dataset_profil.json"
    # EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    # NAME_COLLECTION_EMBEDDING = "profil_embedding_MINILM"
    # DIM_MODEL = 384 

    EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
    NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN_test"
    DIM_MODEL = 1024 

    BATCH_SIZE_EMBEDDING = 16

    #LANCEMENT DES ETAPES
    
    # ETAPE 1 : PRE PROCESS DT : Extraction, structuration, synthèse et résumé des profils
    start_dataset = time.perf_counter()
    creation_profil(week = WEEK, year = YEAR,client = CLIENT,model_LLM = MODEL_LLM,folder_export = "./data", file_export = "dataset_profil")

    end_dataset= time.perf_counter()
    print(f"\nTemps total du script pre-process est : {timedelta(seconds = (end_dataset - start_dataset)  )}\n")


    # ETAPE 2 : CREATION DES COLLECTIONS MongoDB : collection embedding et collection méta + indexation

    collections(path_dataset = DATASET_FOLDER_JSON,
                embedding_model = EMBEDDING_MODEL,
                name_collection_embedding = NAME_COLLECTION_EMBEDDING,
                dim_model = DIM_MODEL,
                batch_size_embedding = BATCH_SIZE_EMBEDDING)



#****************************************************************************************************
                # LANCEMENT PROGRAMME
#****************************************************************************************************

if __name__ == '__main__' :
    main()
