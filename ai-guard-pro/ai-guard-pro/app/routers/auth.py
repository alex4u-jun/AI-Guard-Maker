from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database.connection import get_db
from app.database.models import Tenant, TenantToken
from app.core.security import create_access_token, create_refresh_token, verify_token
from app.core.config import settings
from app.schema.guardrail_schema import LoginRequest, TokenResponse, RefreshRequest

router = APIRouter(prefix="/v1/auth", tags=["인증"])

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    tenant = db.query(Tenant).filter(
        Tenant.tenant_id == request.tenant_id,
        Tenant.is_active == True
    ).first()

    if not tenant or tenant.secret_key != request.secret_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="tenant_id 또는 secret_key가 올바르지 않습니다."
        )

    access_token  = create_access_token(tenant.tenant_id, tenant.secret_key, settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_token = create_refresh_token(tenant.tenant_id, tenant.secret_key, settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    expired_dt    = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    # ⑦ Clean up expired tokens (on login, delete that tenant's expired tokens)
    try:
        db.query(TenantToken).filter(
            TenantToken.tenant_id  == tenant.tenant_id,
            TenantToken.expired_dt <  datetime.utcnow()
        ).delete(synchronize_session=False)
    except Exception:
        pass

    db_token = TenantToken(
        tenant_id=tenant.tenant_id,
        access_token=access_token,
        refresh_token=refresh_token,
        expired_dt=expired_dt
    )
    db.add(db_token)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        tenant_id=tenant.tenant_id,
        tenant_name=tenant.tenant_name
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshRequest, db: Session = Depends(get_db)):
    db_token = db.query(TenantToken).filter(
        TenantToken.refresh_token == request.refresh_token,
        TenantToken.is_revoked == False
    ).first()

    if not db_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="유효하지 않은 refresh token")

    tenant = db.query(Tenant).filter(Tenant.tenant_id == db_token.tenant_id).first()
    tenant_id = verify_token(request.refresh_token, tenant.secret_key)
    if not tenant_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="만료된 refresh token")

    # Revoke the existing token
    db_token.is_revoked = True

    # Issue a new token
    access_token  = create_access_token(tenant.tenant_id, tenant.secret_key, settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_token = create_refresh_token(tenant.tenant_id, tenant.secret_key, settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    expired_dt    = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    new_token = TenantToken(
        tenant_id=tenant.tenant_id,
        access_token=access_token,
        refresh_token=refresh_token,
        expired_dt=expired_dt
    )
    db.add(new_token)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        tenant_id=tenant.tenant_id,
        tenant_name=tenant.tenant_name
    )

@router.post("/logout")
async def logout(db: Session = Depends(get_db), tenant=Depends(__import__('app.core.security', fromlist=['get_current_tenant']).get_current_tenant)):
    db.query(TenantToken).filter(
        TenantToken.tenant_id == tenant.tenant_id,
        TenantToken.is_revoked == False
    ).update({"is_revoked": True})
    db.commit()
    return {"message": "로그아웃 완료"}