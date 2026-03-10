from pymongo import MongoClient
import os
from dotenv import load_dotenv

load_dotenv()

def check_db():
    # Use credentials from docker-compose if possible, or try direct
    # Default credentials from docker-compose.yml
    user = "AI4HR_Recruiter_User"
    password = "AhLcR95aa4U4Labt"
    uri = f"mongodb://{user}:{password}@localhost:27027/AI4HR_Recruiter?authSource=admin"
    
    print(f"Connecting to: mongodb://{user}:*****@localhost:27027/...")
    client = MongoClient(uri)
    
    try:
        # Check all dbs
        print("Listing databases...")
        dbs = client.list_database_names()
        print(f"Databases: {dbs}")
        
        target_dbs = ["AI4HR_Recruiter", "resume_search"]
        
        for db_name in target_dbs:
            if db_name in dbs:
                print(f"\n--- Checking DB: {db_name} ---")
                db = client[db_name]
                collections = db.list_collection_names()
                print(f"Collections: {collections}")
                
                for coll_name in collections:
                    count = db[coll_name].count_documents({})
                    print(f" - {coll_name}: {count} documents")
            else:
                print(f"\nDB {db_name} not found.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_db()
