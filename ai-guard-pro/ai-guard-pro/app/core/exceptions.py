"""
AI Guard Pro - Common exceptions & error response definitions
All HTTP exceptions are returned in a consistent format through this module.
"""
import json
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging

logger = logging.getLogger(__name__)


# ── Error code constants ────────────────────────────────────────
class ErrorCode:
    # Authentication/authorization
    INVALID_TOKEN          = "AUTH_001"
    TOKEN_EXPIRED          = "AUTH_002"
    TOKEN_REVOKED          = "AUTH_003"
    TENANT_NOT_FOUND       = "AUTH_004"
    TENANT_INACTIVE        = "AUTH_005"
    IP_NOT_ALLOWED         = "AUTH_006"
    INVALID_SECRET_KEY     = "AUTH_007"

    # Rate Limit
    RATE_LIMIT_EXCEEDED    = "RATE_001"
    MONTHLY_LIMIT_EXCEEDED = "RATE_002"

    # Request validation
    INVALID_REQUEST        = "REQ_001"
    MESSAGE_EMPTY          = "REQ_002"
    MESSAGE_TOO_LONG       = "REQ_003"
    INVALID_FEEDBACK_TYPE  = "REQ_004"

    # Service
    MODEL_NOT_READY        = "SVC_001"
    VECTOR_EMBED_FAILED    = "SVC_002"
    DB_ERROR               = "SVC_003"
    INTERNAL_ERROR         = "SVC_999"


# ── Standard error response format ───────────────────────────────────
def error_response(code: str, message: str, detail: str = None) -> dict:
    return {
        "error": {
            "code":    code,
            "message": message,
            "detail":  detail,
        }
    }


# ── Custom exception classes ────────────────────────────────────
class GuardRailException(HTTPException):
    def __init__(self, status_code: int, code: str, message: str, detail: str = None):
        super().__init__(
            status_code=status_code,
            detail=error_response(code, message, detail)
        )
        self.error_code = code


class AuthException(GuardRailException):
    def __init__(self, code: str, message: str, detail: str = None):
        super().__init__(401, code, message, detail)


class ForbiddenException(GuardRailException):
    def __init__(self, code: str, message: str, detail: str = None):
        super().__init__(403, code, message, detail)


class RateLimitException(GuardRailException):
    def __init__(self, code: str, message: str, detail: str = None):
        super().__init__(429, code, message, detail)


class BadRequestException(GuardRailException):
    def __init__(self, code: str, message: str, detail: str = None):
        super().__init__(400, code, message, detail)


class ServiceException(GuardRailException):
    def __init__(self, code: str, message: str, detail: str = None):
        super().__init__(503, code, message, detail)


# ── FastAPI global exception handlers ──────────────────────────────
async def guardrail_exception_handler(request: Request, exc: GuardRailException):
    log = {
        "status":     f"{exc.status_code} ERROR",
        "error_code": exc.error_code,
        "path":       str(request.url.path),
        "message":    exc.detail.get("error", {}).get("message") if isinstance(exc.detail, dict) else str(exc.detail),
        "detail":     exc.detail.get("error", {}).get("detail")  if isinstance(exc.detail, dict) else None,
    }
    logger.warning(f"[RESPONSE {exc.status_code} ERROR]\n{json.dumps(log, ensure_ascii=False, indent=2)}")
    return JSONResponse(status_code=exc.status_code, content=exc.detail)


async def http_exception_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        content = exc.detail
    else:
        content = error_response("HTTP_ERROR", str(exc.detail))
    log = {
        "status":     f"{exc.status_code} ERROR",
        "error_code": content.get("error", {}).get("code"),
        "path":       str(request.url.path),
        "message":    content.get("error", {}).get("message"),
    }
    logger.warning(f"[RESPONSE {exc.status_code} ERROR]\n{json.dumps(log, ensure_ascii=False, indent=2)}")
    return JSONResponse(status_code=exc.status_code, content=content)


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    fields = ", ".join([f"{'.'.join(str(l) for l in e['loc'])}: {e['msg']}" for e in errors])
    log = {
        "status":     "422 ERROR",
        "error_code": ErrorCode.INVALID_REQUEST,
        "path":       str(request.url.path),
        "message":    "요청 데이터가 올바르지 않습니다.",
        "detail":     fields,
    }
    logger.warning(f"[RESPONSE 422 ERROR]\n{json.dumps(log, ensure_ascii=False, indent=2)}")
    return JSONResponse(
        status_code=422,
        content=error_response(ErrorCode.INVALID_REQUEST, "요청 데이터가 올바르지 않습니다.", fields)
    )


async def internal_exception_handler(request: Request, exc: Exception):
    log = {
        "status":     "500 ERROR",
        "error_code": ErrorCode.INTERNAL_ERROR,
        "path":       str(request.url.path),
        "message":    "서버 내부 오류가 발생했습니다.",
        "detail":     str(exc),
    }
    logger.error(f"[RESPONSE 500 ERROR]\n{json.dumps(log, ensure_ascii=False, indent=2)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=error_response(ErrorCode.INTERNAL_ERROR, "서버 내부 오류가 발생했습니다. 잠시 후 다시 시도해주세요.")
    )