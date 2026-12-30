"""
AI Guard Pro - Authentication & security middleware
"""
import logging
from datetime import datetime, timedelta
from typing import Optional
from collections import defaultdict

from jose import JWTError, jwt
from fastapi import Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import TenantToken, Tenant, AIGuardQueryLog
from app.core.exceptions import (
    AuthException, ForbiddenException, RateLimitException, ErrorCode
)

logger  = logging.getLogger(__name__)
security = HTTPBearer()

# ── In-memory request counter (for per-minute Rate Limit) ─────────────
# { tenant_id: { "minute": "2026-03-27T14:35", "count": 42 } }
_request_counter: dict = defaultdict(lambda: {"minute": "", "count": 0})


# ── JWT token creation ─────────────────────────────────────────
def create_access_token(tenant_id: str, secret_key: str, expires_minutes: int = 60) -> str:
    expire  = datetime.utcnow() + timedelta(minutes=expires_minutes)
    payload = {"sub": tenant_id, "exp": expire, "type": "access"}
    return jwt.encode(payload, secret_key, algorithm="HS256")


def create_refresh_token(tenant_id: str, secret_key: str, expires_days: int = 30) -> str:
    expire  = datetime.utcnow() + timedelta(days=expires_days)
    payload = {"sub": tenant_id, "exp": expire, "type": "refresh"}
    return jwt.encode(payload, secret_key, algorithm="HS256")


def verify_token(token: str, secret_key: str) -> Optional[str]:
    """Verify signature + expiry"""
    try:
        payload = jwt.decode(token, secret_key, algorithms=["HS256"])
        return payload.get("sub")
    except JWTError as e:
        logger.warning(f"[verify_token] JWT 검증 실패: {e}")
        return None


def _extract_tenant_id_unverified(token: str) -> Optional[str]:
    """Extract only tenant_id without verifying the signature (for tenant lookup)"""
    try:
        payload = jwt.decode(
            token, key="",
            options={"verify_signature": False, "verify_exp": False},
            algorithms=["HS256"]
        )
        return payload.get("sub")
    except Exception as e:
        logger.error(f"[auth] 토큰 파싱 실패: {e}")
        return None


def _get_client_ip(request: Request) -> str:
    """Extract the real client IP (including proxy headers)"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_ip_allowlist(tenant: Tenant, ip: str) -> None:
    """IP whitelist check"""
    if not tenant.allowed_ips:
        return  # allow all if not configured
    allowed = [x.strip() for x in tenant.allowed_ips.split(",") if x.strip()]
    if not allowed:
        return
    if ip not in allowed:
        logger.warning(f"[auth] IP 차단 - tenant: {tenant.tenant_id}, ip: {ip}")
        raise ForbiddenException(
            ErrorCode.IP_NOT_ALLOWED,
            f"허용되지 않은 IP입니다: {ip}"
        )


def _check_rate_limit(tenant: Tenant) -> None:
    """Check requests per minute (in-memory)"""
    if not tenant.rate_limit or tenant.rate_limit <= 0:
        return
    tid     = tenant.tenant_id
    now_min = datetime.utcnow().strftime("%Y-%m-%dT%H:%M")
    counter = _request_counter[tid]

    if counter["minute"] != now_min:
        # new minute → reset
        counter["minute"] = now_min
        counter["count"]  = 0

    counter["count"] += 1

    if counter["count"] > tenant.rate_limit:
        logger.warning(f"[rate_limit] 초과 - tenant: {tid}, count: {counter['count']}/{tenant.rate_limit}")
        raise RateLimitException(
            ErrorCode.RATE_LIMIT_EXCEEDED,
            f"분당 요청 한도({tenant.rate_limit}회)를 초과했습니다.",
            f"현재 분 요청 수: {counter['count']}"
        )


def _check_monthly_limit(tenant: Tenant, db: Session) -> None:
    """Check monthly request count (DB query)"""
    if not tenant.monthly_limit or tenant.monthly_limit <= 0:
        return
    now   = datetime.utcnow()
    start = datetime(now.year, now.month, 1)
    count = db.query(AIGuardQueryLog).filter(
        AIGuardQueryLog.tenant_id == tenant.tenant_id,
        AIGuardQueryLog.reg_dt   >= start
    ).count()
    if count >= tenant.monthly_limit:
        logger.warning(f"[monthly_limit] 초과 - tenant: {tenant.tenant_id}, count: {count}/{tenant.monthly_limit}")
        raise RateLimitException(
            ErrorCode.MONTHLY_LIMIT_EXCEEDED,
            f"월간 요청 한도({tenant.monthly_limit:,}회)를 초과했습니다.",
            f"이번 달 요청 수: {count:,}"
        )


# ── Main authentication dependency ──────────────────────────────────────
async def get_current_tenant(
        request:     Request,
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db:          Session = Depends(get_db)
) -> Tenant:
    token = credentials.credentials
    if token.startswith("Bearer "):
        token = token[7:]

    # ① Extract tenant_id (before signature verification)
    tenant_id = _extract_tenant_id_unverified(token)
    if not tenant_id:
        raise AuthException(ErrorCode.INVALID_TOKEN, "유효하지 않은 토큰 형식입니다.")

    # ② Look up the tenant
    tenant = db.query(Tenant).filter(
        Tenant.tenant_id == tenant_id,
        ).first()
    if not tenant:
        raise AuthException(ErrorCode.TENANT_NOT_FOUND, "존재하지 않는 고객사입니다.")
    if not tenant.is_active:
        raise AuthException(ErrorCode.TENANT_INACTIVE, "비활성화된 고객사입니다. 관리자에게 문의하세요.")

    # ③ Verify JWT signature + expiry
    verified_id = verify_token(token, tenant.secret_key)
    if not verified_id:
        raise AuthException(ErrorCode.TOKEN_EXPIRED, "토큰이 만료되었거나 서명이 올바르지 않습니다. 다시 로그인해주세요.")

    # ④ Check whether the DB token is revoked + expired
    db_token = db.query(TenantToken).filter(
        TenantToken.access_token == token,
        TenantToken.is_revoked   == False,
        TenantToken.expired_dt   >  datetime.utcnow(),
        ).first()
    if not db_token:
        raise AuthException(ErrorCode.TOKEN_REVOKED, "폐기되었거나 만료된 토큰입니다. 다시 로그인해주세요.")

    # ⑤ IP whitelist
    client_ip = _get_client_ip(request)
    _check_ip_allowlist(tenant, client_ip)

    # ⑥ Rate Limit (per minute)
    _check_rate_limit(tenant)

    # ⑦ Monthly limit (to avoid async load: check with only 1% probability, or a separate scheduler is recommended)
    # Querying the DB on every request adds load → check only once per 100 requests
    import random
    if random.randint(1, 100) == 1:
        _check_monthly_limit(tenant, db)

    logger.info(f"[auth] 인증 성공 - tenant: {tenant_id}, ip: {client_ip}")
    return tenant