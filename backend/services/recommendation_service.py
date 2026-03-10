"""
recommendation_service.py
-------------------------
Thin service wrapper around the existing core recommendation logic.
Imports and calls existing functions WITHOUT modifying them.
"""

import io
import uuid
import logging
from typing import Literal

import pandas as pd
from openai import AzureOpenAI

# ── existing core imports ──────────────────────────────────────────────────
from ai4hr_process.C_recommandation import recommand
from ai4hr_process.utils.mongo_utils import get_database
# ──────────────────────────────────────────────────────────────────────────

from backend.config import settings

logger = logging.getLogger(__name__)

# In-memory store: mission_id → DataFrame result (for Excel export)
_result_cache: dict[str, pd.DataFrame] = {}


def _get_clients():
    """Initialise MongoDB and OpenAI clients once per call."""
    db = get_database()
    coll_embedding = db[settings.NAME_COLLECTION_EMBEDDING]
    coll_meta = db["profil_meta"]
    client = AzureOpenAI(
        api_version=settings.API_VERSION,
        api_key=settings.API_KEY,
        azure_endpoint=settings.AZURE_ENDPOINT,
    )
    return coll_embedding, coll_meta, client


def run_recommendation(
    mission_text: str,
    search_type: Literal["lexical", "semantic", "hybrid"] = "hybrid",
) -> tuple[str, list[dict]]:
    """
    Run the full recommendation pipeline for a single mission.

    Returns:
        mission_id : unique id for this run (used to retrieve Excel later)
        results    : list of ranked profile dicts
    """
    coll_embedding, coll_meta, client = _get_clients()

    logger.info("Running recommendation | search_type=%s | mission='%s'", search_type, mission_text[:60])

    result = recommand(
        EMBEDDING_MODEL=settings.EMBEDDING_MODEL,
        COLL_EMBEDDING=coll_embedding,
        COLL_META=coll_meta,
        CLIENT=client,
        type_search=search_type,
        filter_profil=[],
        mission_text=mission_text,
        k_retrieve=settings.K_RETRIEVE,
        threshold=settings.THRESHOLD,
        lim_profil=settings.LIM_PROFIL,
        agreg_weights=settings.AGREG_WEIGHTS,
        weight_semantic=settings.WEIGHT_SEMANTIC,
        text_rerank=settings.TEXT_RERANK,
        model_LLM=settings.MODEL_LLM,
        weight_score_LLM=settings.WEIGHT_SCORE_LLM,
        weight_rank_LLM=settings.WEIGHT_RANK_LLM,
        folder_json_final=None,  # disable disk write
        model="Qwen",
    )

    df = pd.DataFrame(result)
    mission_id = str(uuid.uuid4())
    _result_cache[mission_id] = df

    # Keep only the most recent 20 results in memory
    if len(_result_cache) > 20:
        oldest = next(iter(_result_cache))
        del _result_cache[oldest]

    records = df.to_dict(orient="records")
    return mission_id, records


def export_excel(mission_id: str) -> io.BytesIO:
    """
    Generate an Excel file from a cached result.

    Returns:
        BytesIO stream ready to be sent as a file response.

    Raises:
        KeyError if mission_id is not found in cache.
    """
    df = _result_cache[mission_id]
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False, engine="openpyxl")
    buffer.seek(0)
    return buffer
