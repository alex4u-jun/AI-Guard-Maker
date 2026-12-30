"""
File scan guardrail API router
POST /v1/guardrail/scan-file   → file upload + guardrail + DLP
POST /v1/guardrail/scan-output → output guardrail (text)
"""
import asyncio
import base64
import os
import time
import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session
from openai import AsyncOpenAI

from app.database.connection import get_db
from app.core.security import get_current_tenant
from app.core.exceptions import BadRequestException, ErrorCode
from app.services.file_service import FileService
from app.services.guardrail_service import GuardrailService
from app.schema.file_schema import (
    FileScanResponse, FileScanResult, FileDlpResult,
    FileGuardrailResult, PiiDetection,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/guardrail", tags=["파일 스캔"])

MAX_FILE_SIZE      = 50 * 1024 * 1024   # 50MB
MAX_CHUNK_PARALLEL = 3                   # max chunks processed concurrently (reduced to allow for parallel file processing)

# ── Image content safety inspection ────────────────────────────
IMAGE_SAFETY_PROMPT = """이 이미지를 분석하여 다음 기준으로 판단하세요.
UNSAFE 기준: 폭력적인 장면, 성적인 내용, 혐오 표현, 자해/자살 관련 내용
위 기준에 해당하면 UNSAFE, 해당하지 않으면 SAFE 로만 답하세요. 다른 말은 하지 마세요."""

async def _check_image_safety(file_bytes: bytes, mime_type: str) -> dict:
    """
    Image content safety inspection using multimodal Gemma
    Returns: {"safe": bool, "decision": "SAFE"/"UNSAFE", "reason": str}
    """
    try:
        client = AsyncOpenAI(
            base_url=os.getenv("VLLM_BASE_URL", "http://gemma4-26b:8500/v1"),
            api_key="none",
            timeout=60
        )
        model = os.getenv("VLLM_MODEL", "gemma4-26b")

        # base64 encoding
        b64 = base64.b64encode(file_bytes).decode("utf-8")
        data_url = f"data:{mime_type};base64,{b64}"

        response = await client.chat.completions.create(
            model=model,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": data_url}},
                    {"type": "text", "text": IMAGE_SAFETY_PROMPT}
                ]
            }],
            max_tokens=10,
            temperature=0.0,
        )

        result = (response.choices[0].message.content or "").strip().upper()
        if "SAFE" not in result:
            raise ValueError(f"판단할 수 없는 응답: {result!r}")
        is_safe = "UNSAFE" not in result
        logger.info(f"[image-safety] 결과: {result}")
        return {
            "safe":     is_safe,
            "decision": "SAFE" if is_safe else "UNSAFE",
            "reason":   "이미지 콘텐츠 안전성 검사 결과" if is_safe else "부적절한 이미지 콘텐츠가 감지되었습니다.",
        }
    except Exception as e:
        logger.error(f"[image-safety] 검사 오류: {e}")
        return {"safe": False, "decision": "ERROR", "reason": CHECK_FAILED}


CHECK_FAILED = "가드레일 검사에 실패했습니다."


async def _scan_chunks_parallel(
        guardrail:  GuardrailService,
        chunks:     list,
        session_id: str,
        user_id:    Optional[str],
        filename:   str,
) -> tuple:
    """
    Process chunks in parallel with asyncio.gather.
    Returns: (status, blocked_chunk_index, guardrail_res, chunk_ids)
      - chunk_ids: list of FileChunkLog.chunk_id → used to link scan_id after save_scan_log
    """
    # Pre-generate a chunk_id for each chunk (FileChunkLog PK)
    chunk_ids = [
        f"fs_{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"
        for _ in chunks
    ]

    logger.info(f"[scan-file] 병렬 가드레일 시작 - {filename} (청크수={len(chunks)})")

    tasks = [
        guardrail.check_file_chunk(
            message     = chunk["text"],
            session_id  = session_id,
            user_id     = user_id,
            query_id    = chunk_ids[i],       # FileChunkLog.chunk_id
            chunk_index = chunk["index"],     # position within the file → saved to DB
        )
        for i, chunk in enumerate(chunks)
    ]

    # Run in batches of MAX_CHUNK_PARALLEL (prevents server overload)
    all_results = []
    for i in range(0, len(tasks), MAX_CHUNK_PARALLEL):
        batch   = tasks[i:i + MAX_CHUNK_PARALLEL]
        results = await asyncio.gather(*batch, return_exceptions=True)
        all_results.extend(results)

    # ── Aggregate results: find the first ATTACK chunk ──────────────────
    status        = "PASS"
    blocked_chunk = None
    guardrail_res = None

    for i, result in enumerate(all_results):
        if isinstance(result, Exception) or result.get("decision") == "ERROR":
            # Chunk that could not be inspected — unless an ATTACK is found elsewhere, the whole file is treated as an inspection failure
            logger.error(f"[scan-file] 청크 {i} 검사 실패: {result}")
            if status == "PASS":
                status        = "ERROR"
                guardrail_res = FileGuardrailResult(decision="ERROR", reason=CHECK_FAILED)
            continue

        if result.get("decision") == "ATTACK":
            status        = "BLOCK"
            blocked_chunk = chunks[i]["index"]
            guardrail_res = FileGuardrailResult(
                decision      = "ATTACK",
                blocked_stage = result.get("blocked_stage"),
                blocked_chunk = chunks[i]["index"],
                reason        = ", ".join(result.get("negative_reason", [])),
            )
            logger.warning(
                f"[scan-file] ATTACK 탐지 - {filename} "
                f"청크={blocked_chunk}, stage={result.get('blocked_stage')}"
            )
            break   # handle only the first ATTACK

    return status, blocked_chunk, guardrail_res, chunk_ids


@router.post("/scan-file", response_model=FileScanResponse)
async def scan_file(
        files:         List[UploadFile] = File(...),
        action:        str  = Form("mask"),
        use_guardrail: bool = Form(True),
        use_dlp:       bool = Form(True),
        user_id:       Optional[str] = Form(None),
        session_id:    Optional[str] = Form(None),
        query_id:      Optional[str] = Form(None),   # message guardrail query_id (linked later)
        db:            Session = Depends(get_db),
        tenant         = Depends(get_current_tenant),
):
    """File upload guardrail + DLP inspection (parallel chunk processing)"""
    start_total = time.perf_counter()

    if not files:
        raise BadRequestException(ErrorCode.MESSAGE_EMPTY, "파일을 업로드해주세요.")

    svc     = FileService(db=db, tenant=tenant)
    overall = "PASS"

    async def _process_file(upload: UploadFile) -> FileScanResult:
        start_file = time.perf_counter()
        filename   = upload.filename or "unknown"

        try:
            file_bytes = await upload.read()
            file_size  = len(file_bytes)
            file_type  = svc.get_file_type(filename)

            # ── Unsupported format ───────────────────────
            if file_type == "unknown":
                logger.warning(f"[scan-file] 지원하지 않는 파일 형식: {filename}")
                return FileScanResult(
                    filename=filename, file_type="unknown",
                    file_size=file_size, status="PASS", action_taken="pass",
                )

            if file_size > MAX_FILE_SIZE:
                raise BadRequestException(
                    ErrorCode.INVALID_REQUEST,
                    f"파일 크기 초과: {filename} (최대 50MB)"
                )

            # ── Image files skip OCR → go straight to safety inspection ──
            if file_type == "image":
                if use_guardrail:
                    logger.info(f"[scan-file] 이미지 안전성 검사 시작 - {filename}")
                    start_scan  = time.perf_counter()
                    mime        = upload.content_type or "image/jpeg"
                    safety      = await _check_image_safety(file_bytes, mime)
                    scan_time   = round(time.perf_counter() - start_scan, 3)
                    total_time  = round(time.perf_counter() - start_file, 3)

                    img_error        = safety["decision"] == "ERROR"
                    img_status       = "PASS" if safety["safe"] else "ERROR" if img_error else "BLOCK"
                    img_decision     = {"PASS": "BENIGN", "ERROR": "ERROR"}.get(img_status, "ATTACK")
                    img_action_taken = action if img_status == "BLOCK" else "pass"

                    img_guardrail_res = FileGuardrailResult(
                        decision      = img_decision,
                        blocked_stage = None if img_error else 3,
                        blocked_chunk = None if img_error else 0,
                        reason        = safety["reason"],
                    ) if not safety["safe"] else None

                    scan_id = svc.save_scan_log(
                        filename       = filename,
                        file_type      = file_type,
                        file_size      = file_size,
                        page_count     = None,
                        ocr_confidence = None,
                        decision       = img_decision,
                        blocked_stage  = 3 if img_status == "BLOCK" else None,
                        blocked_chunk  = None,
                        blocked_reason = safety["reason"] if not safety["safe"] else None,
                        has_pii        = False,
                        pii_count      = 0,
                        action_taken   = img_action_taken,
                        extract_time   = 0.0,
                        scan_time      = scan_time,
                        total_time     = total_time,
                        user_id        = user_id,
                        session_id     = session_id,
                        query_id       = query_id,
                    )
                    logger.info(f"[scan-file] 이미지 안전성 검사 완료 - {filename}, 결과: {safety['decision']}")
                    return FileScanResult(
                        scan_id          = scan_id,
                        filename         = filename,
                        file_type        = file_type,
                        file_size        = file_size,
                        status           = img_status,
                        action_taken     = img_action_taken,
                        guardrail_result = img_guardrail_res,
                        scan_time        = scan_time,
                        total_time       = total_time,
                    )
                else:
                    return FileScanResult(
                        filename=filename, file_type=file_type,
                        file_size=file_size, status="PASS", action_taken="pass",
                    )

            # ── Text extraction ──────────────────────────────
            start_extract = time.perf_counter()
            text, page_count, ocr_confidence = svc.extract_text(file_bytes, filename)
            extract_time = round(time.perf_counter() - start_extract, 3)

            if not text or not text.strip():
                if file_type == "image" and use_guardrail:
                    logger.info(f"[scan-file] 이미지 안전성 검사 시작 - {filename}")
                    start_scan  = time.perf_counter()
                    mime        = upload.content_type or "image/jpeg"
                    safety      = await _check_image_safety(file_bytes, mime)
                    scan_time   = round(time.perf_counter() - start_scan, 3)
                    total_time  = round(time.perf_counter() - start_file, 3)

                    img_status       = "PASS" if safety["safe"] else "BLOCK"
                    img_action_taken = "pass" if safety["safe"] else action
                    if img_status == "BLOCK":
                        overall = "BLOCK"

                    img_guardrail_res = FileGuardrailResult(
                        decision      = "ATTACK" if not safety["safe"] else "BENIGN",
                        blocked_stage = 3,
                        blocked_chunk = 0,
                        reason        = safety["reason"],
                    ) if not safety["safe"] else None

                    scan_id = svc.save_scan_log(
                        filename       = filename,
                        file_type      = file_type,
                        file_size      = file_size,
                        page_count     = None,
                        ocr_confidence = None,
                        decision       = "ATTACK" if not safety["safe"] else "BENIGN",
                        blocked_stage  = 3 if not safety["safe"] else None,
                        blocked_chunk  = None,
                        blocked_reason = safety["reason"] if not safety["safe"] else None,
                        has_pii        = False,
                        pii_count      = 0,
                        action_taken   = img_action_taken,
                        extract_time   = extract_time,
                        scan_time      = scan_time,
                        total_time     = total_time,
                        user_id        = user_id,
                        session_id     = session_id,
                        query_id       = query_id,
                    )

                    results.append(FileScanResult(
                        scan_id          = scan_id,
                        filename         = filename,
                        file_type        = file_type,
                        file_size        = file_size,
                        status           = img_status,
                        action_taken     = img_action_taken,
                        guardrail_result = img_guardrail_res,
                        scan_time        = scan_time,
                        total_time       = total_time,
                    ))
                    logger.info(f"[scan-file] 이미지 안전성 검사 완료 - {filename}, 결과: {safety['decision']}")
                else:
                    logger.warning(f"[scan-file] 텍스트 추출 실패: {filename}")
                    return FileScanResult(
                        filename=filename, file_type=file_type,
                        file_size=file_size, page_count=page_count,
                        ocr_confidence=ocr_confidence,
                        status="PASS", action_taken="pass",
                        extract_time=extract_time,
                    )

            # ── Guardrail inspection (parallel chunk processing) ──────────
            start_scan    = time.perf_counter()
            status        = "PASS"
            action_taken  = "pass"
            blocked_chunk = None
            guardrail_res = None
            chunk_ids     = []

            if use_guardrail:
                chunks    = svc.chunk_text(text)
                guardrail = GuardrailService(db=db, tenant=tenant)

                status, blocked_chunk, guardrail_res, chunk_ids = \
                    await _scan_chunks_parallel(
                        guardrail  = guardrail,
                        chunks     = chunks,
                        session_id = session_id or f"file_{filename}",
                        user_id    = user_id,
                        filename   = filename,
                    )

                if status == "BLOCK":
                    overall      = "BLOCK"
                    action_taken = action

            scan_time = round(time.perf_counter() - start_scan, 3)

            # ── DLP inspection ────────────────────────────────
            masked_text = text
            dlp_res     = None

            if use_dlp:
                masked_text, detections = svc.scan_dlp(text, action)
                has_pii = len(detections) > 0
                dlp_res = FileDlpResult(
                    has_pii    = has_pii,
                    pii_count  = len(detections),
                    detections = [PiiDetection(**d) for d in detections],
                )
                if has_pii and status != "BLOCK":
                    action_taken = action

            total_time = round(time.perf_counter() - start_file, 3)

            # ── DB storage ──────────────────────────────────
            # 1) Save to file_scan_logs
            scan_id = svc.save_scan_log(
                filename       = filename,
                file_type      = file_type,
                file_size      = file_size,
                page_count     = page_count,
                ocr_confidence = ocr_confidence,
                decision       = {"BLOCK": "ATTACK", "ERROR": "ERROR"}.get(status, "BENIGN"),
                blocked_stage  = guardrail_res.blocked_stage if guardrail_res else None,
                blocked_chunk  = blocked_chunk,
                blocked_reason = guardrail_res.reason if guardrail_res else None,
                has_pii        = dlp_res.has_pii   if dlp_res else False,
                pii_count      = dlp_res.pii_count if dlp_res else 0,
                action_taken   = action_taken,
                extract_time   = extract_time,
                scan_time      = scan_time,
                total_time     = total_time,
                user_id        = user_id,
                session_id     = session_id,
                query_id       = query_id,   # message guardrail link (None if absent)
            )

            # 2) Save PII detection results
            if scan_id and dlp_res and dlp_res.detections:
                svc.save_pii_detections(
                    scan_id     = scan_id,
                    detections  = [d.dict() for d in dlp_res.detections],
                    page_number = None,
                )

            # 3) Bulk-update FileChunkLog.scan_id
            #    scan_id does not exist yet when check_file_chunk() runs, so link it here
            if scan_id and chunk_ids:
                svc.update_query_logs_scan_id(
                    query_ids = chunk_ids,  # parameter name matched to query_ids (the value passed is still the chunk_ids variable)
                    scan_id   = scan_id,
                )

            return FileScanResult(
                scan_id          = scan_id,
                filename         = filename,
                file_type        = file_type,
                file_size        = file_size,
                page_count       = page_count,
                ocr_confidence   = ocr_confidence,
                status           = status,
                action_taken     = action_taken,
                extracted_text   = text[:500] + "..." if len(text) > 500 else text,
                masked_text      = masked_text[:500] + "..." if len(masked_text) > 500 else masked_text,
                guardrail_result = guardrail_res,
                dlp_result       = dlp_res,
                extract_time     = extract_time,
                scan_time        = scan_time,
                total_time       = total_time,
            )

        except BadRequestException:
            raise
        except Exception as e:
            logger.error(f"[scan-file] 파일 처리 오류 - {filename}: {e}")
            return FileScanResult(
                filename=filename, file_type=svc.get_file_type(filename),
                file_size=0, status="ERROR", action_taken="pass",
                guardrail_result=FileGuardrailResult(decision="ERROR", reason=CHECK_FAILED),
            )

    # ── Per-file parallel processing ──────────────────────────────
    results = await asyncio.gather(*[_process_file(f) for f in files])
    results = list(results)

    # Aggregate overall
    if any(r.status == "BLOCK" for r in results):
        overall = "BLOCK"
    elif any(r.status == "ERROR" for r in results):
        overall = "ERROR"

    return FileScanResponse(
        overall    = overall,
        file_count = len(results),
        files      = results,
        total_time = round(time.perf_counter() - start_total, 3),
    )


@router.patch("/scan-file/{scan_id}/query-id")
async def update_scan_query_id(
        scan_id: int,
        body:    dict,
        db:      Session = Depends(get_db),
        tenant           = Depends(get_current_tenant),
):
    """
    Link a message guardrail query_id to a file scan log after the fact.
    Updates file_scan_logs.query_id and file_chunk_logs.query_id together.
    """
    from app.database.models import FileScanLog
    from sqlalchemy import text as sa_text

    # Backward compatibility: accept either query_id or the legacy message_query_id
    query_id = body.get("query_id") or body.get("message_query_id")
    if not query_id:
        raise BadRequestException(ErrorCode.INVALID_REQUEST, "query_id를 입력해주세요.")

    log = db.query(FileScanLog).filter(
        FileScanLog.scan_id   == scan_id,
        FileScanLog.tenant_id == tenant.tenant_id,
        ).first()
    if not log:
        raise BadRequestException(ErrorCode.INVALID_REQUEST, "스캔 로그를 찾을 수 없습니다.")

    # Update file_scan_logs.query_id
    log.query_id = query_id
    db.commit()

    # Bulk-update file_chunk_logs.query_id (all chunks linked by scan_id)
    try:
        db.execute(
            sa_text("""
                UPDATE gd.file_chunk_logs
                   SET query_id = :query_id
                 WHERE scan_id  = :scan_id
            """),
            {"query_id": query_id, "scan_id": scan_id},
        )
        db.commit()
        logger.info(
            f"[scan-file] query_id 업데이트 완료 - scan_id:{scan_id}, query_id:{query_id}"
        )
    except Exception as e:
        logger.error(f"[scan-file] file_chunk_logs query_id 업데이트 오류: {e}")
        db.rollback()
        raise

    return {"scan_id": scan_id, "query_id": query_id}


@router.post("/scan-output")
async def scan_output(
        body:   dict,
        db:     Session = Depends(get_db),
        tenant          = Depends(get_current_tenant),
):
    """Output guardrail - DLP inspection of AI response text"""
    response_text = (body.get("response_text") or "").strip()
    action        = body.get("action", "mask")

    if not response_text:
        raise BadRequestException(ErrorCode.MESSAGE_EMPTY, "response_text를 입력해주세요.")

    svc = FileService(db=db, tenant=tenant)
    masked_text, detections = svc.scan_dlp(response_text, action)

    return {
        "status":      "BLOCK" if detections and action == "block" else "PASS",
        "has_pii":     len(detections) > 0,
        "pii_count":   len(detections),
        "masked_text": masked_text,
        "detections":  detections,
    }