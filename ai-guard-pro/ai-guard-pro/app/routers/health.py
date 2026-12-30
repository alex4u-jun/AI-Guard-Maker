from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
import httpx

from app.database.connection import get_db
from app.core.config import settings
from app.schema.guardrail_schema import HealthResponse

router = APIRouter(tags=["헬스체크"])

@router.get("/v1/health", response_model=HealthResponse)
async def health_check(db: Session = Depends(get_db)):
    """Check server status"""

    # DB status
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    # Ollama status
    ollama_status = "ok"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL.replace('/v1', '')}/api/tags")
            if resp.status_code != 200:
                ollama_status = "error"
    except Exception:
        ollama_status = "error"

    overall = "ok" if db_status == "ok" else "degraded"

    return HealthResponse(status=overall, db=db_status, ollama=ollama_status)
