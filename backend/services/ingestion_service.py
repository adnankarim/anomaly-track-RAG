import json
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any, Callable

from ai4hr_process.B_collection import collections
from ai4hr_process.utils.mongo_utils import get_database

from backend.config import settings


REPO_ROOT = Path(__file__).resolve().parents[2]
_ingestion_jobs: dict[str, dict[str, Any]] = {}
_jobs_lock = threading.Lock()


def _resolve_dataset_path(dataset_path: str) -> Path:
    raw_path = Path(dataset_path)
    if not raw_path.is_absolute():
        raw_path = REPO_ROOT / raw_path

    resolved = raw_path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Dataset not found: {resolved}")
    if resolved.suffix.lower() != ".json":
        raise ValueError("Only JSON dataset files are supported.")

    return resolved


def ingest_dataset(dataset_path: str) -> dict[str, Any]:
    resolved_path = _resolve_dataset_path(dataset_path)

    with resolved_path.open("r", encoding="utf-8") as handle:
        dataset = json.load(handle)

    if not isinstance(dataset, list):
        raise ValueError("Dataset JSON must contain a list of consultant profiles.")

    collections(
        path_dataset=str(resolved_path),
        embedding_model=settings.EMBEDDING_MODEL,
        name_collection_embedding=settings.NAME_COLLECTION_EMBEDDING,
        batch_size_embedding=settings.BATCH_SIZE_EMBEDDING,
        dim_model=settings.EMBEDDING_DIM,
    )

    return {
        "dataset_path": str(resolved_path),
        "profiles_count": len(dataset),
        "embedding_collection": settings.NAME_COLLECTION_EMBEDDING,
        "meta_collection": "profil_meta",
        "status": "completed",
    }


def ingest_uploaded_dataset(filename: str, content: bytes, on_progress: Callable[[str], None] = lambda m: None) -> dict[str, Any]:
    if not filename.lower().endswith(".json"):
        raise ValueError("Only JSON dataset files are supported.")

    try:
        dataset = json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Uploaded file is not valid UTF-8 JSON.") from exc

    if not isinstance(dataset, list):
        raise ValueError("Dataset JSON must contain a list of consultant profiles.")

    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(dataset, handle, ensure_ascii=False)
            temp_path = Path(handle.name)

        collections(
            path_dataset=str(temp_path),
            embedding_model=settings.EMBEDDING_MODEL,
            name_collection_embedding=settings.NAME_COLLECTION_EMBEDDING,
            batch_size_embedding=settings.BATCH_SIZE_EMBEDDING,
            dim_model=settings.EMBEDDING_DIM,
            progress_callback=on_progress,
        )
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)

    return {
        "dataset_path": filename,
        "profiles_count": len(dataset),
        "embedding_collection": settings.NAME_COLLECTION_EMBEDDING,
        "meta_collection": "profil_meta",
        "status": "completed",
    }


def clear_database() -> dict[str, Any]:
    db = get_database()
    collection_names = [name for name in db.list_collection_names() if not name.startswith("system.")]

    for name in collection_names:
        db[name].drop()

    return {
        "status": "completed",
        "database_name": db.name,
        "deleted_collections": collection_names,
        "deleted_count": len(collection_names),
    }


def create_ingestion_job(filename: str) -> dict[str, Any]:
    job_id = str(uuid.uuid4())
    job = {
        "job_id": job_id,
        "filename": filename,
        "status": "queued",
        "progress": "Received dataset file...",
        "result": None,
        "error": None,
    }
    with _jobs_lock:
        _ingestion_jobs[job_id] = job
    return job.copy()


def get_ingestion_job(job_id: str) -> dict[str, Any] | None:
    with _jobs_lock:
        job = _ingestion_jobs.get(job_id)
        return job.copy() if job else None


def run_ingestion_job(job_id: str, filename: str, content: bytes) -> None:
    def update_progress(msg: str):
        with _jobs_lock:
            if job_id in _ingestion_jobs:
                _ingestion_jobs[job_id]["progress"] = msg

    with _jobs_lock:
        if job_id in _ingestion_jobs:
            _ingestion_jobs[job_id]["status"] = "running"
            _ingestion_jobs[job_id]["progress"] = "Starting ingestion pipeline..."

    try:
        result = ingest_uploaded_dataset(filename, content, on_progress=update_progress)
        with _jobs_lock:
            if job_id in _ingestion_jobs:
                _ingestion_jobs[job_id]["status"] = "completed"
                _ingestion_jobs[job_id]["progress"] = "Ingestion successfully completed."
                _ingestion_jobs[job_id]["result"] = result
    except Exception as exc:
        with _jobs_lock:
            if job_id in _ingestion_jobs:
                _ingestion_jobs[job_id]["status"] = "failed"
                _ingestion_jobs[job_id]["error"] = str(exc)
