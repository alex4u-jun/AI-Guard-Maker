"""
AI Guard Pro - FastAPI app entry point
"""
import logging
import sys
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.core.exceptions import (
    GuardRailException,
    guardrail_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    internal_exception_handler,
)
from app.routers import guardrail, auth, health, stats, file_scan

# ── Logging setup ─────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/guardrail.log", encoding="utf-8"),
    ]
)
logger = logging.getLogger(__name__)


# ── Lifecycle ──────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("[startup] AI Guard Pro 서버 시작")
    yield
    logger.info("[shutdown] AI Guard Pro 서버 종료")


# ── App creation ───────────────────────────────────────────────
app = FastAPI(
    title="AI Guard Pro",
    version="1.0.0",
    description="3단계 가드레일 API (키워드·정규식 → 벡터 유사도 → LLM 분류, 3단계 전에 질문 재작성)",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # production: ["https://your-domain.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global exception handlers ──────────────────────────────────────
app.add_exception_handler(GuardRailException,    guardrail_exception_handler)
app.add_exception_handler(HTTPException,          http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception,              internal_exception_handler)

# ── Router registration ───────────────────────────────────────────
app.include_router(auth.router)
app.include_router(health.router)
app.include_router(guardrail.router)
app.include_router(stats.router)
app.include_router(file_scan.router)