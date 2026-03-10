import json
import os
from pymongo import MongoClient
from dotenv import load_dotenv
from ai4hr_process.B_collection import collections

load_dotenv()

def ingest_all():
    # 1. Configuration
    json_path = "data/dataset_profil.json"
    db_name = os.getenv("DB_NAME", "AI4HR_Recruiter")
    uri = os.getenv("DB_URI")
    
    print(f"Reading {json_path}...")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    client = MongoClient(uri)
    db = client[db_name]
    
    # 2. Clear existing to ensure fresh state
    print(f"Cleaning existing collections in {db_name}...")
    db.consultants.delete_many({})
    db.profil_meta.delete_many({})
    db.profil_embedding_QWEN_test.delete_many({}) # Match existing naming
    
    # 3. Insert into consultants
    print(f"Inserting {len(data)} consultants...")
    db.consultants.insert_many(data)
    
    # 4. Run embedding pipeline (this also creates profil_meta)
    print("Starting vectorization pipeline...")
    EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
    NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN_test"
    DIM_MODEL = 1024 
    BATCH_SIZE_EMBEDDING = 16
    
    collections(path_dataset = json_path,
                embedding_model = EMBEDDING_MODEL,
                name_collection_embedding = NAME_COLLECTION_EMBEDDING,
                dim_model = DIM_MODEL,
                batch_size_embedding = BATCH_SIZE_EMBEDDING)
    
    print("\nIngestion and Vectorization complete.")

if __name__ == "__main__":
    ingest_all()
