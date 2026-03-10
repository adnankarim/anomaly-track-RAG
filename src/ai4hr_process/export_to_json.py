"""
export_to_json.py
-----------------
Exports all key MongoDB collections to local JSON files, excluding embedding vectors.

Output files (in ./data/export/):
    - profil_meta.json             : all consultant profile metadata
    - profil_embedding_no_vec.json : all chunks with their text, WITHOUT the embedding vectors
"""

import os
import json
from bson import ObjectId
from datetime import datetime, date
from dotenv import load_dotenv

from ai4hr_process.utils.mongo_utils import get_database

load_dotenv()


# -------------------------------------------------------
# Helper: make ObjectId / datetime JSON-serialisable
# -------------------------------------------------------
def _default(obj):
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def export_collection(collection, output_path: str, exclude_fields: list[str] = None):
    """
    Export a MongoDB collection to a JSON file.

    Args:
        collection     : pymongo collection object
        output_path    : full path for the output .json file
        exclude_fields : list of field names to strip from each document (e.g. ['embedding'])
    """
    projection = {"_id": 0}  # always exclude _id to keep the JSON clean
    if exclude_fields:
        for field in exclude_fields:
            projection[field] = 0

    documents = list(collection.find({}, projection))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(documents, f, ensure_ascii=False, indent=2, default=_default)

    print(f"✅  Exported {len(documents):,} documents → {output_path}")


def main():
    db = get_database()

    export_dir = "./data/export"

    # 1. profil_meta — all fields
    export_collection(
        collection=db["profil_meta"],
        output_path=f"{export_dir}/profil_meta.json"
    )

    # 2. profil_embedding — all fields EXCEPT the vector
    #    automatically detects any collection whose name starts with "profil_embedding"
    embedding_collections = [
        name for name in db.list_collection_names()
        if name.startswith("profil_embedding")
    ]

    if embedding_collections:
        for coll_name in embedding_collections:
            safe_name = coll_name.replace("/", "_")
            export_collection(
                collection=db[coll_name],
                output_path=f"{export_dir}/{safe_name}_no_vec.json",
                exclude_fields=["embedding"]
            )
    else:
        print("⚠️  No profil_embedding collection found in the database.")


if __name__ == "__main__":
    main()
