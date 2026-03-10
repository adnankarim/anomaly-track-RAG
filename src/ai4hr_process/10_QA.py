
#****************************************************************************************************
                 # CONSTITUTION QUESTIONS ET FICHIER POUR EVALUATION
#****************************************************************************************************



from pymongo import MongoClient
from bson import ObjectId, Decimal128
from datetime import datetime, date, timedelta
import json
import time
import pandas as pd
import csv

from ai4hr_process.utils.mongo_utils import get_database, extraction_semaine_mercatos, base_consultants
from ai4hr_process.utils.profils_utils import extract_profil, data_structure
from ai4hr_process.utils.dt_utils import extract_field

start = time.time()
start1 = time.process_time()

SEMAINE = 11
YEAR = 2025

#1. Connexion au serveur local MongoDB et à la base de données AI4HR
db = get_database()

#1.Extraction des consultants pour un mercato donné sur l'année 2025
liste_mercato_detail = extraction_semaine_mercatos(db,SEMAINE,YEAR)
print("Collection mercato, les clés définies sont :",liste_mercato_detail.keys())


# Collection Mercato
#-------------------------------------------------------------------------------------

result=[]
for id_consult, id_user, status in zip(liste_mercato_detail['consultant_id'],liste_mercato_detail['user_ids'],liste_mercato_detail['status']):
    result.append({
        "user_id": id_user,
        "consultant_id": id_consult,
        "status": status
    })

df = pd.DataFrame(result)

#Filtre sur ceux qui ont un ou deux consultants affectés
df_one = df[
    df.groupby("user_id")["consultant_id"].transform("nunique") <= 1
]

#Filtre sur status NOK
df_nok = df[df['status']=='NOK']

#Filtre sur users_cible
user_cible = [ObjectId('61fbaf16fa5c7d2f6cb5b6c1'),ObjectId('62459c5c3f355f035afb72a2'),ObjectId('6502f861900915c168d2478f'), ObjectId('65e590e051115b0b6ef5294d')]
resultats=[]
for id_consult, id_user, status in zip(liste_mercato_detail['consultant_id'],liste_mercato_detail['user_ids'],liste_mercato_detail['status']):
    if id_user in user_cible :      
        # print(f"id consultant est {id_consult} - id user est {id_user} - status est {status}") 
        resultats.append({
            "consultant_id": id_consult,
            "user_id": id_user,
            "status": status
        })

df_cible = pd.DataFrame(resultats)





def base_finale(df):
    #Ajout infos à partir de Collection Users
    #-------------------------------------------------------------------------------------

    list_id = [ObjectId(x) for x in df['user_id'].tolist()]
    cursor = db['users'].find({"_id": {"$in": list_id }})

    users = []
    print("\n la liste des users est :\n")                          
    for doc in cursor:
        name = doc.get("name")
        id = doc.get("_id")
        interet = "/".join(extract_field(doc,"interests.value"))

        print(f"{id} / {name} / {interet} ")
        users.append({
            "user_id": id,
            "name_user": name,
            "interet": interet
        })

    df_users = pd.DataFrame(users)

    #Ajout infos à partir de Collection Consultants
    #-------------------------------------------------------------------------------------

    list_id_consult = [ObjectId(x) for x in df['consultant_id'].tolist()]

    cursor = db['consultants'].find({"_id": {"$in": list_id_consult }})

    consultants=[]
    print("\n la liste des consultants est : \n")
    for doc in cursor:
        name = doc.get("name")
        id = doc.get("_id")
        consultants.append({
            "consultant_id": id,
            "name_consultant": name,
        })

        print(f" {id} / {name} ")

    df_consultant = pd.DataFrame(consultants)


    # Constitution BASE FINALE
    #-------------------------------------------------------------------------------------

    df_merge1  = pd.merge(df,df_users, on='user_id', how='left')
    df_final = pd.merge(df_merge1,df_consultant,on='consultant_id',how='left')
    df_trie = df_final.sort_values(by="user_id")

    print("La base QA est : \n", df_trie)
    

    df_trie.to_excel(f"QA_{SEMAINE}-2025_all.xlsx",index = False)



#Lancement
# base_finale(df_one)
base_finale(df)