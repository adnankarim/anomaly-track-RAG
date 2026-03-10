#------------------------------------------------------------------------
# EXPLICATION SCRIPT : B_collection.py
#------------------------------------------------------------------------
'''
Ce script a pour objectif de :
    chunker le texte du dataset
    faire les embedding
    créer deux collections MongoDB à partir d'un dataset de profils consultants.

Pipeline global :
    chunker les profils en chunks adaptés pour le modèle d'embedding
    réalisation des embeddings
    création des collections
    indexation pour optimiser les recherches et les filtres.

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
	Création de 2 collections : une collection « métas », une collection « embedding »
	Création de 3 index : un index de filtres sur la collection « Métas », 2 index de recherches pour la collection « embedding »


'''
#------------------------------------------------------------------------


import time

# Timer total
start_total = time.perf_counter()

from pathlib import Path

from ai4hr_process.utils.mongo_utils import get_database
from ai4hr_process.utils.profils_utils import lecture_json
from ai4hr_process.utils.chunk_utils import chunk_cv_dataframe
from ai4hr_process.utils.index_filtres_utils import index_filtres,index_lexical, index_semantique

import pandas as pd
from datetime import timedelta

from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer

#pour le token contenu dans .env (chargement des variables)
import os
from dotenv import load_dotenv
load_dotenv()

token = os.getenv("HF_TOKEN")

from typing import Callable

def collections(path_dataset : str=None,
                embedding_model : str=None,
                name_collection_embedding : str=None,
                batch_size_embedding : int=16,
                dim_model : int=None,
                progress_callback: Callable[[str], None] = lambda m: None):
    """
    Fonction pour créer les collections MongoDB à partir d'un dataset JSON.
    
    Args:
        dataset_name_json (str): Nom du fichier JSON contenant le dataset.
        embedding_model (str): Modèle d'embedding à utiliser.
        name_collection_embedding (str): Nom de la collection MongoDB pour les embeddings.
        batch_size_embedding (int): Taille de batch pour le calcul des embeddings, à ajuster selon la mémoire GPU disponible.
        dim_model (int): dimension du modèle d'embedding choisi, nécessaire pour la création de l'index vectoriel dans MongoDB

    """

    #1. Connexion au serveur local MongoDB et à la base de données AI4HR
    db = get_database()

    #2. Lecture du dataset
    progress_callback(f"Loading {path_dataset}...")
    dataset = lecture_json (path_dataset)
    df_set = pd.DataFrame(dataset)

    progress_callback("Loading tokenizer...")
    # Initialisation du tokenizer du modèle étudié 
    tokenizer = AutoTokenizer.from_pretrained(embedding_model,token = token)

    #---------------------------------------------------------------------------------------------------------------------------
    #3. Constitution DataFrame Chunk
    #---------------------------------------------------------------------------------------------------------------------------
    progress_callback("Chunking CV texts...")
    start_chunk = time.perf_counter()
    df_chunk_cv = chunk_cv_dataframe (tokenizer,df_set,'synth_profil')
    end_chunk = time.perf_counter()

    #---------------------------------------------------------------------------------------------------------------------------
    #4 Embedding
    #---------------------------------------------------------------------------------------------------------------------------

    progress_callback("Loading SentenceTransformer model...")
    start_embedding = time.perf_counter()
    # Chargement du modèle
    model = SentenceTransformer(embedding_model, device='cuda', token=token)

    # Création des embeddings
    texts = df_chunk_cv['chunk_text'].tolist()
    progress_callback(f"Computing vector embeddings for {len(texts)} chunks...")
    # embeddings = model.encode(
    #     texts,
    #     batch_size=16
    # )

    embeddings = model.encode( texts, 
                              batch_size=batch_size_embedding,
                              convert_to_tensor=True,   # True pour obtenir un tensor PyTorch (plus rapide pour GPU)
                              normalize_embeddings=True # optionnel, souvent utile pour cosine similarity
)


    df_chunk_cv['embedding'] = embeddings.tolist()

    end_embedding = time.perf_counter()


    #---------------------------------------------------------------------------------------------------------------------------
    #5 Constitution collection MongoDB  : une pour les métadonnées (Profil_meta) et une pour les chunks avec embeddings (Profil_embedding)
    #---------------------------------------------------------------------------------------------------------------------------
    progress_callback("Writing vector embeddings to MongoDB...")

    #Suppression d'une collection "embedding" si elle existe
    if name_collection_embedding in db.list_collection_names():
        db[name_collection_embedding].drop()


    #Insertion des données dans la collection profil_embedding
    coll_embed = db[name_collection_embedding]
    coll_embed.delete_many({})

    if not df_chunk_cv.empty:
        dict_embedding = df_chunk_cv.to_dict(orient='records')
        coll_embed.insert_many(dict_embedding)


    #Insertion des données dans la collection profil_meta
    coll_meta = db['profil_meta']

    coll_meta.delete_many({})
    coll_meta.insert_many(dataset)


    #---------------------------------------------------------------------------------------------------------------------------
    #6 Création des index sur les collections
    #---------------------------------------------------------------------------------------------------------------------------
    progress_callback("Rebuilding MongoDB vector search indexes...")

    #Index pour la collection des métas qui servira pour le filtrage
    index_filtres(coll_meta)

    #Index lexical pour la collection contenant les embeddings
    index_lexical(coll_embed)

    #Index semantique pour la collection contenant les embeddings
    index_semantique(coll_embed,EMBEDDING_DIM = dim_model)    
    

    # -------------------------------------------------------------------
    # 7. Monitoring
    # -------------------------------------------------------------------
    print(f"{coll_embed.count_documents({})} Chunks insérés dans la collection embedding nommé {coll_embed.name} ")
    print(f"{coll_meta.count_documents({})} Profils insérés dans la collection méta nommé {coll_meta.name}")

    # liste des index existants
    results = list(coll_embed.list_search_indexes())
    for index in results:
        print(f"\nListe des index existants sur la collection {name_collection_embedding} est {index}")

    print(f"Temps chunking     : {timedelta(seconds=end_chunk - start_chunk)}")
    print(f"Temps embedding    : {timedelta(seconds=end_embedding - start_embedding)}")
    print(f"Temps total script : {timedelta(seconds=time.perf_counter() - start_total)}")


#****************************************************************************************************
                # LANCEMENT PROGRAMME
#****************************************************************************************************

def main():
    DATASET_NAME_JSON = "dataset_profil.json"
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    NAME_COLLECTION_EMBEDDING = "profil_embedding_MINILM"
    DIM_MODEL = 384 

    # EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
    # NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN"
    # DIM_MODEL = 1024 

    BATCH_SIZE_EMBEDDING = 16


    collections(dataset_name_json = DATASET_NAME_JSON,
                embedding_model = EMBEDDING_MODEL,
                name_collection_embedding = NAME_COLLECTION_EMBEDDING,
                dim_model = DIM_MODEL,
                batch_size_embedding = BATCH_SIZE_EMBEDDING)
    
if __name__ == '__main__' :
        main()

