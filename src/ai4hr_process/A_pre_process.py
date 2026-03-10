#------------------------------------------------------------------------
# EXPLICATION SCRIPT : A_pre_process.py
#------------------------------------------------------------------------
'''
Ce script a pour objectif de :
    Créer un dataset par profil consultant, 
        en regroupant les différentes informations par domaine d'expertise,
        en créant des indicateurs synthétiques
        en définissant des règles de structuration des données pour les valeurs manquantes
    

Pipeline global :
    choisir les consultants pour un mercato donné
    lier les TD aux profils consultants
    extraire et structurer les TD des consultants
    définir différents indicateurs
    créer une synthèse des TD

Etapes du script :
    1. Connexion à la base de données MongoDB.  
    2. Extraction des consultants pour un mercato donné.
    3. Extraction des TD pour un mercato donné.
    4. Statistiques sur la base MongoDB
    5. Extraction et structuration des profils pour les TD.
    6. Organisation des données  + export json, csv et excel.

En sortie :
    Un dataset par profil consultant avec les informations du TD, au format json, csv et excel
    
'''
#------------------------------------------------------------------------
import time
from datetime import timedelta
from ai4hr_process.utils.mongo_utils import get_database, extraction_semaine_mercatos, base_consultants
from ai4hr_process.utils.profils_utils import extract_profil, data_structure
import os
import pandas as pd
from dotenv import load_dotenv

from openai import AzureOpenAI

load_dotenv()

# Timer total
start_total = time.perf_counter()

#****************************************************************************************************
                # DEFINITION FONCTION POUR LANCEMENT PROGRAMME
#****************************************************************************************************

def creation_profil(week : int = 11, year : int = 2025,
                    client : str = None,model_LLM : str = "gpt-4o-mini",
                    folder_export : str = "./data/dataset_profil", file_export : str = "dataset_profil") -> None :
    #1. Connexion au serveur local MongoDB et à la base de données AI4HR
    db = get_database()

    #2.Extraction des consultants pour un mercato donné sur l'année 2025
    liste_mercato_detail = extraction_semaine_mercatos(db,week,year)

    try :
        #3. Extraction des TD pour un mercato donné
        cursor_avec_TD, cursor_sans_TD, nb_sans_TD = base_consultants(db,liste_mercato_detail)
        
        # Quelques informations et stats
        print(f"\nPour le mercato de la semaine S{week}-2025 : ")
        print(f"Nb de consultants est {len(liste_mercato_detail['consultant_id'])} dont {nb_sans_TD} sans TD\n")
        nb_base = len(liste_mercato_detail['consultant_id']) - nb_sans_TD

        print("la liste des consultants sans TD est : ")

        liste_sans_TD = []
        for doc in cursor_sans_TD:
            print(f"{doc['_id']} - {doc['name']} ")
            output ={'consultant_id': doc['_id'], 
                     'name': doc['name']}
            liste_sans_TD.append(output)
        df_liste_sans_TD =  pd.DataFrame(liste_sans_TD)        
        df_liste_sans_TD.to_excel(f"./result/Liste_consultants_sans_TD_{week}_{year}.xlsx", index=False)


        print(f"\nLa base d'étude concerne {nb_base} consultants")
        
        #4. Extraction et structuration des profils pour les TD
        profil = extract_profil(cursor_avec_TD)

        #5. Construction de la synthèse et du résumé par profil  + export csv et excel
        start_summary = time.perf_counter()
        data_structure(input = profil, client = client ,model_LLM = model_LLM, folder_export = folder_export, file_export  = file_export)
        end_summary = time.perf_counter()

        print("----------------------------------------")
        print(f" - Temps pour les Résumés par LLM via {model_LLM} : {timedelta(seconds = end_summary - start_summary)}")
        print(f"\nFichiers {file_export}  créés dans le répertoire {folder_export} ")

    except ValueError as e:
        print(e)


#****************************************************************************************************
                # LANCEMENT PROGRAMME
#****************************************************************************************************

def main():
    # Initialisation du client OpenAI
    CLIENT = AzureOpenAI(
        api_version="2024-02-01",
        api_key=os.getenv("API_KEY"),
        azure_endpoint=os.getenv("AZURE_ENDPOINT")
    )

    MODEL_LLM = "gpt-4o-mini"

    # INITIALISATION PARAMETRES pour le mercato
    WEEK = 11
    YEAR = 2025
    
    #lancement
    creation_profil(week = WEEK, year = YEAR,client = CLIENT,model_LLM = MODEL_LLM,folder_export = "data", file_export = "dataset_profil")

    end_total = time.perf_counter()
    print(f"\nTemps total du script pre-process est : {timedelta(seconds = (end_total - start_total)  )}\n")

if __name__ == '__main__' :
    main()
