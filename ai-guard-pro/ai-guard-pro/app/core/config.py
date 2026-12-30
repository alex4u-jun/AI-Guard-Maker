from pydantic_settings import BaseSettings
import os
import logging
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

# Compute the project root path relative to this config.py file
# app/core/config.py → the root is 2 levels up
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Settings(BaseSettings):
    # DB
    DATABASE_URL: str

    # JWT
    JWT_ALGORITHM:                  str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_TOKEN_EXPIRE_DAYS:   int = 30

    # API Keys
    OPENAI_API_KEY:    str = ""
    GOOGLE_API_KEY:    str = ""
    ANTHROPIC_API_KEY: str = ""

    # ── vLLM (Gemma-4-26B local server) ──────────────────────
    VLLM_BASE_URL: str = "http://localhost:8500/v1"
    VLLM_MODEL:    str = "gemma-26b"

    # ── Ollama (for fallback, kept as before) ─────────────────────────
    OLLAMA_BASE_URL:        str = "http://192.168.0.23:11434/v1"
    OLLAMA_REWRITE_MODEL:   str = "gemma3:4b"
    OLLAMA_GUARDRAIL_MODEL: str = "gemma3:4b"

    # ── Provider settings (can be overridden via env) ──────────────
    # vllm is the default (uses Gemma-4-26B)
    REWRITE_PROVIDER: str = "vllm"
    REWRITE_MODEL:    str = "gemma-26b"
    STAGE3_PROVIDER:  str = "vllm"
    STAGE3_MODEL:     str = "gemma-26b"

    # Server
    PORT: int = 9001
    HOST: str = "0.0.0.0"

    # Thresholds
    STAGE2_HIGH_THRESHOLD:    float = 0.75
    STAGE2_LOW_THRESHOLD:     float = 0.30
    STAGE3_HIGH_THRESHOLD:    float = 0.90
    STAGE3_LOW_THRESHOLD:     float = 0.30
    SESSION_ATTACK_THRESHOLD: int   = 3
    SAME_CATEGORY_THRESHOLD:  int   = 3
    HIGH_RISK_SCORE:          int   = 70

    class Config:
        env_file = ".env"


settings = Settings()


class ModelLoader:
    """
    Loads only the BGE embedding model (singleton)
    Stage 3 was switched to vLLM, so loading the SLM model is not needed
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        # Absolute path relative to the project root
        bge_dir  = os.path.join(_BASE_DIR, "slm_model", "embedding_model")
        bge_name = "BAAI/bge-m3"

        logger.info(f"[ModelLoader] BASE_DIR: {_BASE_DIR}")
        logger.info(f"[ModelLoader] BGE 경로: {bge_dir}/{bge_name}")

        # [Stage 2] BGE embedding model
        bge_path = os.path.join(bge_dir, bge_name)
        if not os.path.exists(bge_path):
            logger.info(f"[2단계] BGE 모델 없음. 다운로드: {bge_path}")
            tmp = SentenceTransformer(bge_name)
            tmp.save(bge_path)

        self.bge_model = SentenceTransformer(bge_path)
        logger.info(f"[2단계] BGE 임베딩 모델 로드 완료: {bge_path}")

        # [Stage 3] Switched to vLLM → loading the SLM model is not needed
        self.tokenizer = None
        self.slm_model = None
        logger.info("[3단계] vLLM 사용 → 로컬 SLM 모델 로드 스킵")

        self._initialized = True


model_loader = ModelLoader()
