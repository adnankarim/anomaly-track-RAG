import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # MongoDB
    DB_URI: str = os.getenv("DB_URI", "mongodb://localhost:27017/")
    DB_NAME: str = os.getenv("DB_NAME", "AI4HR_Recruiter")

    # Azure OpenAI
    API_KEY: str = os.getenv("API_KEY", "")
    AZURE_ENDPOINT: str = os.getenv("AZURE_ENDPOINT", "")
    API_VERSION: str = "2024-02-01"
    MODEL_LLM: str = "gpt-4o-mini"

    # Embedding
    EMBEDDING_MODEL: str = "Qwen/Qwen3-Embedding-0.6B"
    NAME_COLLECTION_EMBEDDING: str = "profil_embedding_QWEN_test"
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")
    EMBEDDING_DIM: int = 1024
    BATCH_SIZE_EMBEDDING: int = 16

    # Recommendation defaults
    K_RETRIEVE: int = 40
    THRESHOLD: float = 0.7
    LIM_PROFIL: int = 10
    WEIGHT_SEMANTIC: float = 0.6
    WEIGHT_SCORE_LLM: float = 0.5
    WEIGHT_RANK_LLM: float = 0.2
    TEXT_RERANK: str = "summary"
    AGREG_WEIGHTS: dict = {
        "skills": 0.4,
        "experiences": 0.3,
        "business_domain": 0.1,
        "education": 0.1,
        "profile": 0.05,
        "languages": 0.05,
    }


settings = Settings()
