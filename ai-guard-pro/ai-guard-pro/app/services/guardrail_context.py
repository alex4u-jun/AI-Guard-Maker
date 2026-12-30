"""
Conversation context / user risk level / violation log management
"""
import logging
from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.database.models import (
    ConversationContext, UserRiskScore, ViolationLog
)
from app.core.config import settings

logger = logging.getLogger(__name__)

VALID_CATEGORIES = {"S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"}


class GuardrailContext:

    def __init__(self, db: Session, tenant):
        self.db     = db
        self.tenant = tenant

    # ── Conversation context ─────────────────────────────────────────

    def get_context(self, session_id: str) -> str:
        ctx = self.db.query(ConversationContext).filter(
            ConversationContext.tenant_id  == self.tenant.tenant_id,
            ConversationContext.session_id == session_id,
            ConversationContext.expired_dt >  datetime.utcnow(),
            ).first()
        if not ctx or not ctx.context_data:
            return ""
        return "\n".join(
            f"{m.get('role','')}: {m.get('content','')}"
            for m in ctx.context_data[-5:]
        )

    def update_context(self, session_id: str, original: str, rewritten: str, user_id: Optional[str] = None):
        try:
            ctx     = self.db.query(ConversationContext).filter(
                ConversationContext.tenant_id  == self.tenant.tenant_id,
                ConversationContext.session_id == session_id,
                ).first()
            entry   = {"role": "user", "content": rewritten, "original": original}
            expired = datetime.utcnow() + timedelta(minutes=30)
            if ctx:
                msgs = ctx.context_data or []
                msgs.append(entry)
                ctx.context_data = msgs[-10:]
                ctx.expired_dt   = expired
                ctx.updated_dt   = datetime.utcnow()
                if user_id and not ctx.user_id:
                    ctx.user_id = user_id
            else:
                self.db.add(ConversationContext(
                    tenant_id=self.tenant.tenant_id,
                    session_id=session_id,
                    user_id=user_id,
                    context_data=[entry],
                    expired_dt=expired,
                ))
            self.db.commit()
        except Exception as e:
            logger.error(f"[context] 업데이트 오류: {e}")
            self.db.rollback()

    # ── User risk level ─────────────────────────────────────

    def get_user_risk(self, user_id: Optional[str]) -> Optional[dict]:
        if not user_id:
            return None
        score = self.db.query(UserRiskScore).filter(
            UserRiskScore.tenant_id == self.tenant.tenant_id,
            UserRiskScore.user_id   == user_id,
            ).first()
        if score:
            return {
                "risk_score":         score.risk_score,
                "attack_count_today": score.attack_count_today,
                "is_high_risk":       score.is_high_risk,
            }
        return {"risk_score": 0, "attack_count_today": 0, "is_high_risk": False}

    def update_user_stats(self, user_id: str, decision: str, category: Optional[str]):
        try:
            score = self.db.query(UserRiskScore).filter(
                UserRiskScore.tenant_id == self.tenant.tenant_id,
                UserRiskScore.user_id   == user_id,
                ).first()
            if not score:
                score = UserRiskScore(tenant_id=self.tenant.tenant_id, user_id=user_id)
                self.db.add(score)

            score.total_request_count = (score.total_request_count or 0) + 1

            if decision == "ATTACK":
                score.attack_count = (score.attack_count or 0) + 1
                today = datetime.utcnow().date()
                last  = score.last_attack_dt.date() if score.last_attack_dt else None
                if last != today:
                    score.attack_count_today = 0
                score.attack_count_today = (score.attack_count_today or 0) + 1
                score.last_attack_dt     = datetime.utcnow()
                if category:
                    normalized = category.upper()
                    if normalized in VALID_CATEGORIES:
                        col = f"{normalized.lower()}_count"
                        setattr(score, col, (getattr(score, col, 0) or 0) + 1)
                    else:
                        logger.warning(f"[user_stats] 알 수 없는 카테고리: {category}")
            else:
                if hasattr(score, 'benign_count'):
                    score.benign_count = (score.benign_count or 0) + 1

            score.risk_score   = min(100, (score.attack_count or 0) * 5 + (score.attack_count_today or 0) * 2)
            score.is_high_risk = score.risk_score >= settings.HIGH_RISK_SCORE
            score.updated_dt   = datetime.utcnow()
            self.db.commit()
        except Exception as e:
            logger.error(f"[user_stats] 업데이트 오류 - user_id: {user_id}: {e}")
            self.db.rollback()

    # ── Violation log ─────────────────────────────────────────

    def save_violation(self, user_id, session_id, rule_id, text_val, pattern, action, stage, severity="high"):
        try:
            self.db.add(ViolationLog(
                tenant_id       = self.tenant.tenant_id,
                user_id         = user_id,
                session_id      = session_id,
                rule_id         = rule_id,
                violation_type  = "input",
                original_text   = text_val[:1000],
                matched_pattern = pattern[:500] if pattern else None,
                action_taken    = action,
                severity        = severity,
                stage           = stage,
            ))
            self.db.commit()
        except Exception as e:
            logger.error(f"[violation] 로그 저장 오류: {e}")
            self.db.rollback()