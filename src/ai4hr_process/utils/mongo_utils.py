from pymongo import MongoClient
from bson import ObjectId, Decimal128

from ai4hr_process.utils.dt_utils import extract_field

import os
from dotenv import load_dotenv

load_dotenv()

DB_URI = os.getenv("DB_URI")
DB_NAME = os.getenv("DB_NAME")

#****************************************************************************************************
                # LES FONCTIONS UTILITAIRES POUR LES EXTRACTIONS MONGODB
#****************************************************************************************************

#1. Connexion au serveur local MongoDB et à la base de données AI4HR
def get_database() : 
    client = MongoClient(DB_URI)
    db = client[DB_NAME]
    return db 


#2. Extraction des informations du mercato
#---------------------------------------------------------------------------------------------------------------------------

def extraction_semaine_mercatos(db,semaine,an) :
    cursor_mercatos = db['mercatos'].find({ "year": an, "week" : semaine,"category": ObjectId('64e5bc2a900915c168d2004d')})
    
    liste_mercatos_detail = {
        "year": an,
        "week": semaine,
        "consultant_id": [],
        "user_ids": [],
        "status": []
    }

    for doc in cursor_mercatos:
        liste_mercatos_detail = {
        "year" : doc.get('year'),
        "week" : doc.get('week'),
        "consultant_id" : extract_field(doc, 'consultants._id',uniq=False),
        "user_ids" : extract_field(doc, 'consultants.affectation',uniq=False),
        "status" : extract_field(doc, 'consultants.status',uniq=False)
               }
    
    if liste_mercatos_detail["consultant_id"] == []:
        print(f"!!! WARNING !!! Le mercato de la semaine {semaine} de {an} n'existe pas")

    return liste_mercatos_detail

#3. Constitution Base d'études : lien avec mercatos et la collection consultants
#---------------------------------------------------------------------------------------------------------------------------

def base_consultants(db,liste_mercato,val=0) :
    
    if not liste_mercato.get('consultant_id'):
        raise ValueError("Pas de mercato, La liste des consultants est vide")

    #Extraction des TD existants du mercato choisi : exclusion des TD vides ou des TD non renseignés
    cursor = db['consultants'].find({"_id" : {"$in": liste_mercato['consultant_id']},
                                    "td": {"$ne": None},                      # td non vide
                                    "td.experiences.0": {"$exists": True},    # experiences non vide
                                    "td.degrees.0": {"$exists": True},        # diplomes non vide
                                     }).limit(val) 
      

    #Extraction des TD inexistants du mercato choisi
    cursor_sans_TD = db['consultants'].find({"_id": {"$in": liste_mercato["consultant_id"]},
                                "$or": [
                                        # 1) TD totalement vide (null)
                                        {"td": None},

                                        # 2) TD présent mais tous les champs internes vides
                                        {
                                            "td": {"$ne": None},
                                            "td.degrees": {"$size": 0},
                                            "td.empowerments": {"$size": 0},
                                            "td.spokenLanguages": {"$size": 0},
                                            "td.experiences": {"$size": 0},
                                            "td.technicalDocumentDescriptions": {"$size": 0}
                                        }
                                        ]
                                })
    
    nb_cursor2 = db['consultants'].count_documents({"_id": {"$in": liste_mercato["consultant_id"]},
                                "$or": [
                                        # 1) TD totalement vide (null)
                                        {"td": None},

                                        # 2) TD présent mais tous les champs internes vides
                                        {
                                            "td": {"$ne": None},
                                            "td.degrees": {"$size": 0},
                                            "td.empowerments": {"$size": 0},
                                            "td.spokenLanguages": {"$size": 0},
                                            "td.experiences": {"$size": 0},
                                            "td.technicalDocumentDescriptions": {"$size": 0}
                                        }
                                        ]
                                })
    return cursor, cursor_sans_TD, nb_cursor2
