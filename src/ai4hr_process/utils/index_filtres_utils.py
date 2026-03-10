from pymongo import MongoClient
from pymongo.operations import SearchIndexModel

from ai4hr_process.utils.mongo_utils import get_database

import pandas as pd


NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN"

# Initialize MongoDB collections
db = get_database()
coll_embeddings = db[NAME_COLLECTION_EMBEDDING]
coll_profil = db["profil_meta"]

#---------------------------------------------------------------------------------------------------------------------------------
#Définition des filtres sur la collection Profil_metas
#---------------------------------------------------------------------------------------------------------------------------------

# Indexation de la collection métas

def index_filtres(collection) :
    """
    Création d'un index sur les champs utilisés pour le filtrage dans la collection des profils.
    Args:
        collection: collection MongoDB à indexer
    """
    collection.create_index(
        [
            ("skills", 1),
            ("schools", 1),
            ("nb_year_experiences", 1)
        ],
        name="index_filtres"
    )
    print(f"Index de filtre créé sur la collection {collection.name}")


def get_filtered_id(collection,
    skills: list[str] | None = None,
    schools: list[str] | None = None,
    year_experience: int | None = None
   ):
    
    """
    Pré-filtre les profils sur profil_metas et retourne les profil_id.
    
    Args:
        skills: liste de compétences requises (IN)
        schools: liste d'écoles (IN)  
        year_experience: expérience minimum
    """


    filter_conditions = {}

    # filtre par compétences
    if skills:
        filter_conditions["skills"] = {"$in": skills}
    
    # filtre par écoles
    if schools:
        filter_conditions["schools"] = {"$in": schools}

    # filtre par années d'expérience
    if year_experience is not None:
        filter_conditions["nb_year_experiences"] = {"$gte": year_experience}

    # Récupération des profil_id correspondant aux filtres
    cursor_profil = collection.find(filter_conditions, 
                                    projection = {"profil_id": 1, "_id": 0},
                                    hint = "index_filtres")
    liste_id_filtre = [str(doc["profil_id"]) for doc in cursor_profil]


    return  liste_id_filtre

#---------------------------------------------------------------------------------------------------------------------------------
#Indexation de la collection "profil_embedding" pour une recherche lexicale avec définition d'un filtre sur profil_id
#---------------------------------------------------------------------------------------------------------------------------------

#définition

def index_lexical(collection):
    """
    Création d'un index de recherche lexicale sur la collection des embeddings.
    L'index permet de faire des recherches textuelles sur le champ "chunk_text" 
    et de filtrer sur des valeurs exactes du champ "profil_id".
    Args:
        collection: collection MongoDB à indexer
    """
    def_index_lexical = SearchIndexModel(
            name="index_lexical",
            type="search",
            definition={
                "mappings": {
                    "dynamic": False,
                    "fields": {"chunk_text": {"type": "string"},
                            "profil_id" : {"type" : "string","analyzer" : "lucene.keyword","searchAnalyzer": "lucene.keyword"} #pour filtrer sur des valeurs exactes
                            }
                            }
                        }       
        )

    # suppression de l'index si existant
    try:
        collection.drop_search_index("index_lexical")
        print("Index existant supprimé.")
    except Exception as e:
        print("Aucun index existant à supprimer ou erreur ignorée, on continue.")
    
    #création de l'index    
    try:
        collection.create_search_index(def_index_lexical)
        print(f"\nIndex lexical créé sur la collection {collection.name}")
    except Exception as e:
        print(f"\nImpossible de créer l'index lexical (nécessite MongoDB Atlas) : {e}")

#---------------------------------------------------------------------------------------------------------------------------------
#Indexation de la collection "profil_embedding" pour une recherche sémantique avec définition d'un filtre sur profil_id
#---------------------------------------------------------------------------------------------------------------------------------

def index_semantique(collection,EMBEDDING_DIM = 1024):

    #Indexation de la collection "profil_embedding" pour une recherche sémantique

    def_index_semantique = SearchIndexModel(
            name="index_semantique",
            type="vectorSearch",
            definition={
                "fields": [
                    {
                        "type": "vector",
                        "path": "embedding",   # Champ contenant les embeddings
                        "numDimensions": EMBEDDING_DIM,
                        "similarity": "cosine"
                    },
                    {
                        "type": "filter",     # Champ filtrable exact
                        "path": "profil_id"  # Pour appliquer le filtre sur profil_id
                    }
                ]
            },
        )
    # suppression de l'index si existant
    try:
        collection.drop_search_index("index_semantique")
        print("Index existant supprimé.")
    except Exception as e:
        print("Aucun index existant à supprimer ou erreur ignorée, on continue.")
    
    #création de l'index
    try:
        collection.create_search_index(def_index_semantique)
        print(f"\nIndex sémantique créé sur la collection {collection.name}")
    except Exception as e:
        print(f"\nImpossible de créer l'index sémantique (nécessite MongoDB Atlas) : {e}")