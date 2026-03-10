"""
main.py — FastAPI application
Wraps existing AI4HR recommendation pipeline via service layer.
"""

import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, AliasChoices

from backend.services.ingestion_service import (
    clear_database,
    create_ingestion_job,
    get_ingestion_job,
    ingest_dataset,
    run_ingestion_job,
)
from backend.services.recommendation_service import run_recommendation, export_excel
from backend.config import settings

# ── logging ────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


# ── startup: warm up embedding model so first request is fast ──────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        logger.info("Pre-loading embedding model: %s", settings.EMBEDDING_MODEL)
        from ai4hr_process.utils.search_utils import embedding_user
        embedding_user("initialisation", embedding_model=settings.EMBEDDING_MODEL)
        logger.info("Embedding model ready.")
    except Exception:
        logger.exception("Failed to pre-load embedding model — first request may be slow.")
    yield


# ── app ────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI4HR Recommender API",
    description="Recommendation engine for DIN consultant missions",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── schemas ────────────────────────────────────────────────────────────────
class RecommendRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    mission_text: str = Field(
        ...,
        min_length=3,
        description="Description of the mission",
        validation_alias=AliasChoices("mission_text", "mission"),
    )
    search_type: Literal["lexical", "semantic", "hybrid"] = Field(
        "hybrid",
        description="Search algorithm to use",
        validation_alias=AliasChoices("search_type", "searchType"),
    )


class ProfileResult(BaseModel):
    name: str | None = None
    profil_id: str | None = None
    final_score: float | None = None
    retrieve_score: float | None = None
    llm_score: float | None = None
    combined_score: float | None = None
    llm_justification: str | None = None
    search_source: str | None = None
    scoring_method: str | None = None


class RecommendResponse(BaseModel):
    mission_id: str
    mission_text: str
    search_type: str
    count: int
    results: list[dict]


class IngestRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    dataset_path: str = Field(
        ...,
        min_length=3,
        description="Path to dataset_profil.json",
        validation_alias=AliasChoices("dataset_path", "datasetPath"),
    )


class IngestResponse(BaseModel):
    dataset_path: str
    profiles_count: int
    embedding_collection: str
    meta_collection: str
    status: str


class ClearDatabaseResponse(BaseModel):
    status: str
    database_name: str
    deleted_collections: list[str]
    deleted_count: int


class IngestionJobResponse(BaseModel):
    job_id: str
    filename: str
    status: str
    progress: str | None = None
    result: dict | None = None
    error: str | None = None


# ── routes ─────────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/recommend", response_model=RecommendResponse)
async def recommend(req: RecommendRequest):
    """
    Run the recommendation pipeline for a given mission.
    Returns ranked consultant profiles with scores and LLM justification.
    """
    try:
        logger.info("POST /recommend | search_type=%s", req.search_type)
        mission_id, results = run_recommendation(
            mission_text=req.mission_text,
            search_type=req.search_type,
        )
        return RecommendResponse(
            mission_id=mission_id,
            mission_text=req.mission_text,
            search_type=req.search_type,
            count=len(results),
            results=results,
        )
    except Exception as e:
        logger.exception("Error in /recommend")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export/{mission_id}")
async def export(mission_id: str):
    """
    Download the Excel file for a previously computed recommendation.
    The mission_id is returned from POST /recommend.
    """
    try:
        buffer = export_excel(mission_id)
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=recommendation_{mission_id}.xlsx"},
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Mission ID not found or expired. Re-run /recommend first.")
    except Exception as e:
        logger.exception("Error in /export")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest", response_model=IngestResponse)
async def ingest(req: IngestRequest):
    """
    Ingest a full consultant dataset JSON into MongoDB collections and rebuild search indexes.
    """
    try:
        logger.info("POST /ingest | dataset_path=%s", req.dataset_path)
        result = ingest_dataset(req.dataset_path)
        return IngestResponse(**result)
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Error in /ingest")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest-upload", response_model=IngestionJobResponse)
async def ingest_upload(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """
    Queue a consultant dataset upload for ingestion and return a job id immediately.
    """
    try:
        logger.info("POST /ingest-upload | filename=%s", file.filename)
        content = await file.read()
        job = create_ingestion_job(file.filename or "dataset_profil.json")
        background_tasks.add_task(
            run_ingestion_job,
            job["job_id"],
            file.filename or "dataset_profil.json",
            content,
        )
        return IngestionJobResponse(**job)
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Error in /ingest-upload")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ingest-upload/{job_id}", response_model=IngestionJobResponse)
async def ingest_upload_status(job_id: str):
    job = get_ingestion_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Ingestion job not found.")
    return IngestionJobResponse(**job)


@app.post("/database/clear", response_model=ClearDatabaseResponse)
async def database_clear():
    """
    Delete all non-system collections from the configured MongoDB database.
    """
    try:
        logger.warning("POST /database/clear | clearing database")
        result = clear_database()
        return ClearDatabaseResponse(**result)
    except Exception as e:
        logger.exception("Error in /database/clear")
        raise HTTPException(status_code=500, detail=str(e))
