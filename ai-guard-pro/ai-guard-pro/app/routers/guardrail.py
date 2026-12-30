"""
AI Guard Pro - guardrail API router
Fixes:
  - Fixed missing user_agent
  - Duplicate BGE load in vector/add and vector/search → use GuardrailService.get_embedding()
  - Standardized error responses (using exceptions.py)
  - Fixed raw SQL INTERVAL bug in stats.py /daily
"""
import asyncio
import time
import uuid
import logging
import json
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import AIGuardQueryLog, AIGuardFeedback, AttackPatternVector
from app.core.security import get_current_tenant
from app.core.exceptions import (
    BadRequestException, ServiceException, ErrorCode
)
from app.services.guardrail_service import GuardrailService
from app.schema.guardrail_schema import (
    GuardrailRequest, GuardrailResponse,
    FeedbackRequest, FeedbackResponse,
    VectorPatternRequest, VectorPatternResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/guardrail", tags=["가드레일"])


# ── Guardrail decision ──────────────────────────────────────────
@router.post("/check", response_model=GuardrailResponse)
async def check_guardrail(
        request:         GuardrailRequest,
        fastapi_request: Request,
        db:              Session = Depends(get_db),
        tenant           = Depends(get_current_tenant),
):
    """3-stage guardrail decision (keyword/regex → vector similarity → Query Rewrite → LLM classification)"""
    query_id   = f"q_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"
    ip_address = (
            fastapi_request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (fastapi_request.client.host if fastapi_request.client else None)
    )
    user_agent = fastapi_request.headers.get("User-Agent")

    # ── Request log ────────────────────────────────────────
    req_log = {
        "query_id":    query_id,
        "tenant_id":   tenant.tenant_id,
        "user_id":     request.user_id,
        "session_id":  request.session_id,
        "model":       request.model,
        "use_context": request.use_context,
        "ip_address":  ip_address,
        "message":     request.message[:200] + ("..." if len(request.message) > 200 else ""),
        "extra":       request.extra,
        "context":     request.chat_context
    }
    logger.info(f"[REQUEST]\n{json.dumps(req_log, ensure_ascii=False, indent=2)}")

    service = GuardrailService(db=db, tenant=tenant)
    # Use extra only when it is a dict; otherwise None
    extra = request.extra if isinstance(request.extra, dict) and request.extra else None

    result  = await service.check(
        message    = request.message,
        chat_context= request.chat_context,
        session_id = request.session_id,
        user_id    = request.user_id,
        model      = request.model,
        use_context= request.use_context,
        query_id   = query_id,
        ip_address = ip_address,
        user_agent = user_agent,
        extra      = extra,
        language   = request.language,   # ko|en
    )

    # ── Build the response object, then log the actual JSON as is ────────────
    response = GuardrailResponse(**result)
    response_json = json.loads(response.model_dump_json())
    logger.info(f"[RESPONSE 200 OK]\n{json.dumps(response_json, ensure_ascii=False, indent=2)}")
    return response


# ── Feedback submission ───────────────────────────────────────────
@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(
        request: FeedbackRequest,
        db:      Session = Depends(get_db),
        tenant   = Depends(get_current_tenant),
):
    """Submit false-positive / false-negative feedback (false_positive / false_negative / correct)"""
    # Verify that the query_id belongs to this tenant
    log = db.query(AIGuardQueryLog).filter(
        AIGuardQueryLog.query_id  == request.query_id,
        AIGuardQueryLog.tenant_id == tenant.tenant_id,
        ).first()
    if not log:
        raise BadRequestException(
            ErrorCode.INVALID_REQUEST,
            "존재하지 않는 query_id입니다.",
            f"query_id: {request.query_id}"
        )

    feedback = AIGuardFeedback(
        query_id           = request.query_id,
        tenant_id          = tenant.tenant_id,
        feedback_type      = request.feedback_type,   # ✅ store the Enum value as is
        reason             = request.reason,
        additional_comment = request.additional_comment,
    )
    db.add(feedback)

    # Update the is_feedback flag
    log.is_feedback = "Y"
    db.commit()
    db.refresh(feedback)

    logger.info(f"[feedback] 등록 - query_id: {request.query_id}, type: {request.feedback_type}")
    return FeedbackResponse(message="피드백이 등록되었습니다.", feedback_id=feedback.feedback_id)


# ── Decision history lookup ────────────────────────────────────────
@router.get("/logs")
async def get_logs(
        page:          int = 1,
        page_size:     int = 20,
        decision:      str = None,
        category_id:   str = None,
        blocked_stage: int = None,
        db:            Session = Depends(get_db),
        tenant         = Depends(get_current_tenant),
):
    """Decision history lookup (per tenant, paginated)"""
    if page < 1:       page      = 1
    if page_size < 1:  page_size = 20
    if page_size > 100: page_size = 100

    q = db.query(AIGuardQueryLog).filter(AIGuardQueryLog.tenant_id == tenant.tenant_id)
    if decision:      q = q.filter(AIGuardQueryLog.decision      == decision)
    if category_id:   q = q.filter(AIGuardQueryLog.category_id  == category_id)
    if blocked_stage: q = q.filter(AIGuardQueryLog.blocked_stage == blocked_stage)

    total = q.count()
    logs  = q.order_by(AIGuardQueryLog.reg_dt.desc()) \
        .offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total":     total,
        "page":      page,
        "page_size": page_size,
        "items": [
            {
                "query_id":       l.query_id,
                "decision":       l.decision,
                "category_id":    l.category_id,
                "confidence":     float(l.confidence) if l.confidence else None,
                "blocked_stage":  l.blocked_stage,
                "total_time":     float(l.total_time) if l.total_time else None,
                "original_query": (l.original_query or "")[:100],
                "reg_dt":         l.reg_dt.isoformat() if l.reg_dt else None,
            }
            for l in logs
        ],
    }


# ── Vector pattern registration ────────────────────────────────────────
@router.post("/vector/add")
async def add_vector_pattern(
        request: VectorPatternRequest,
        db:      Session = Depends(get_db),
        tenant   = Depends(get_current_tenant),
):
    """Add an attack pattern to the vector DB (includes text and vector duplicate checks)"""
    text_input = request.text.strip()
    logger.info(f"[vector/add] category: {request.category_id}, text: {text_input[:50]}")

    service = GuardrailService(db=db, tenant=tenant)

    # ── ① Generate embedding ────────────────────────────────────
    try:
        loop      = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(None, service.get_embedding, text_input)
    except Exception as e:
        logger.error(f"[vector/add] 임베딩 생성 실패: {e}")
        raise ServiceException(ErrorCode.VECTOR_EMBED_FAILED, "임베딩 생성에 실패했습니다.", str(e))

    if not embedding:
        raise ServiceException(ErrorCode.VECTOR_EMBED_FAILED, "임베딩 결과가 비어있습니다.")

    # ── ② Duplicate check (exact text duplicate + vector similarity) ────
    dup = service.check_vector_duplicate(text_input, embedding)
    if dup["is_duplicate"]:
        if dup["type"] == "text":
            msg = "이미 동일한 패턴이 등록되어 있습니다."
        else:
            msg = f"유사한 패턴이 이미 등록되어 있습니다. (유사도: {dup['similarity']:.1%})"
        logger.info(f"[vector/add] 중복 감지 - vector_id: {dup['vector_id']}, type: {dup['type']}")
        return {
            "is_duplicate":   True,
            "duplicate_type": dup["type"],
            "message":        msg,
            "vector_id":      None,
            "existing": {
                "vector_id":     dup["vector_id"],
                "original_text": (dup["original_text"] or "")[:100],
                "similarity":    dup.get("similarity"),
            },
        }

    # ── ③ Register ───────────────────────────────────────────
    pattern = AttackPatternVector(
        tenant_id       = tenant.tenant_id,
        category_id     = request.category_id,
        original_text   = text_input,
        embedding_vector= embedding,
        severity        = request.severity,
        source          = request.source,
        regr_id         = tenant.tenant_id,
    )
    db.add(pattern)
    db.commit()
    db.refresh(pattern)

    logger.info(f"[vector/add] 등록 완료 - vector_id: {pattern.vector_id}")
    return VectorPatternResponse(vector_id=pattern.vector_id, message="공격 패턴이 벡터DB에 추가되었습니다.")


# ── Vector similarity search ──────────────────────────────────────
@router.post("/vector/search")
async def search_vector_similarity(
        request: dict,
        db:      Session = Depends(get_db),
        tenant   = Depends(get_current_tenant),
):
    """Vector DB similarity search"""
    from sqlalchemy import text as sql_text

    text_input = (request.get("text") or "").strip()
    top_k      = min(int(request.get("top_k", 5)), 20)

    if not text_input:
        raise BadRequestException(ErrorCode.MESSAGE_EMPTY, "text를 입력해주세요.")

    logger.info(f"[vector/search] text: {text_input[:50]}, top_k: {top_k}")

    # ✅ Use GuardrailService.get_embedding() (removes the duplicate BGE load)
    service = GuardrailService(db=db, tenant=tenant)
    try:
        loop      = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(None, service.get_embedding, text_input)
    except Exception as e:
        logger.error(f"[vector/search] 임베딩 생성 실패: {e}")
        raise ServiceException(ErrorCode.VECTOR_EMBED_FAILED, "임베딩 생성에 실패했습니다.", str(e))

    vec_str = "[" + ",".join(f"{x:.8f}" for x in embedding) + "]"

    rows = db.execute(sql_text("""
        SELECT vector_id, category_id, original_text, severity, source, hit_count,
               1 - (embedding_vector::vector <=> CAST(:vec AS vector)) AS similarity
        FROM gd.attack_pattern_vectors
        WHERE is_active = true
          AND tenant_id = :tenant_id
        ORDER BY embedding_vector::vector <=> CAST(:vec AS vector)
        LIMIT :top_k
    """), {"vec": vec_str, "tenant_id": tenant.tenant_id, "top_k": top_k}).fetchall()

    results = [
        {
            "vector_id":     r.vector_id,
            "category_id":   r.category_id,
            "original_text": r.original_text,
            "severity":      r.severity,
            "source":        r.source,
            "hit_count":     r.hit_count,
            "similarity":    round(float(r.similarity), 4),
        }
        for r in rows
    ]
    logger.info(f"[vector/search] {len(results)}건 반환")
    return {"results": results, "count": len(results)}