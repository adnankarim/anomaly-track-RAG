import os
import time
from datetime import timedelta
from dotenv import load_dotenv
from ai4hr_process.B_collection import collections

def main():
    load_dotenv()
    
    DATASET_FOLDER_JSON = "./data/dataset_profil.json"
    EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
    NAME_COLLECTION_EMBEDDING = "profil_embedding_QWEN_test"
    DIM_MODEL = 1024 
    BATCH_SIZE_EMBEDDING = 16

    print(f"Starting embedding generation for {DATASET_FOLDER_JSON}...")
    start_time = time.perf_counter()
    
    try:
        collections(path_dataset = DATASET_FOLDER_JSON,
                    embedding_model = EMBEDDING_MODEL,
                    name_collection_embedding = NAME_COLLECTION_EMBEDDING,
                    dim_model = DIM_MODEL,
                    batch_size_embedding = BATCH_SIZE_EMBEDDING)
        
        end_time = time.perf_counter()
        print(f"\nEmbedding generation complete in : {timedelta(seconds = (end_time - start_time))}\n")
    except Exception as e:
        print(f"Error during embedding generation: {e}")

if __name__ == "__main__":
    main()
