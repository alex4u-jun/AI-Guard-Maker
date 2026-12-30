"""
Guardrail DB data loading (with cache)
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models import (
    AIGuardModel, AIGuardCategory, AIGuardRule,
    GuardrailRule, BlockedKeyword, AIGuardTemplate
)
from app.core.cache import (
    cache, cache_key_thresholds, cache_key_ai_guard_rules,
    cache_key_model_config, cache_key_guardrail_rules, cache_key_keywords
)

logger = logging.getLogger(__name__)


class GuardrailLoader:

    def __init__(self, db: Session, tenant):
        self.db     = db
        self.tenant = tenant

    def load_model_config(self) -> dict:
        key    = cache_key_model_config(self.tenant.tenant_id)
        cached = cache.get(key)
        if cached is not None:
            return cached
        try:
            # is_active filter removed → load everything
            # The per-stage is_active check is done in guardrail_stages.py
            models = self.db.query(AIGuardModel).filter(
                AIGuardModel.tenant_id == self.tenant.tenant_id,
                ).all()
            result = {
                m.stage: {
                    "model_id":     m.model_id,
                    "tenant_id":    m.tenant_id,
                    "stage":        m.stage,
                    "model_type":   m.model_type,
                    "provider":     m.provider,
                    "model_name":   m.model_name,
                    "model_path":   m.model_path,
                    "input_price":  float(m.input_price)  if m.input_price  else 0.0,
                    "output_price": float(m.output_price) if m.output_price else 0.0,
                    "is_active":    m.is_active,
                }
                for m in models
            }
            cache.set(key, result, ttl=300)
            return result
        except Exception as e:
            logger.warning(f"[loader] 모델 설정 로드 실패: {e}")
            return {}

    def get_model(self, model_config: dict, stage: str) -> Optional[dict]:
        return model_config.get(stage)

    def load_category_thresholds(self) -> dict:
        key    = cache_key_thresholds(self.tenant.tenant_id)
        cached = cache.get(key)
        if cached is not None:
            return cached
        try:
            cats = self.db.query(AIGuardCategory).filter(
                AIGuardCategory.tenant_id == self.tenant.tenant_id,
                AIGuardCategory.is_active == True
            ).all()
            result = {c.category_id: float(c.threshold) / 100.0 for c in cats if c.threshold}
            cache.set(key, result, ttl=300)
            return result
        except Exception as e:
            logger.warning(f"[loader] 카테고리 임계값 로드 실패: {e}")
            return {}

    def load_ai_guard_rules(self) -> list:
        key    = cache_key_ai_guard_rules(self.tenant.tenant_id)
        cached = cache.get(key)
        if cached is not None:
            return cached
        try:
            rules = self.db.query(AIGuardRule).filter(
                AIGuardRule.is_active == True,
                AIGuardRule.tenant_id == self.tenant.tenant_id,
                ).order_by(AIGuardRule.priority).all()
            result = [
                {
                    "rule_id":              r.rule_id,
                    "tenant_id":            r.tenant_id,
                    "category_id":          r.category_id,
                    "rule_name":            r.rule_name,
                    "rule_type":            r.rule_type,
                    "pattern":              r.pattern,
                    "confidence_threshold": float(r.confidence_threshold) if r.confidence_threshold else 0.75,
                    "action":               r.action,
                    "is_active":            r.is_active,
                    "priority":             r.priority,
                }
                for r in rules
            ]
            cache.set(key, result, ttl=300)
            return result
        except Exception as e:
            logger.warning(f"[loader] AI Guard 규칙 로드 실패: {e}")
            return []

    def load_guardrail_rules(self) -> list:
        key    = cache_key_guardrail_rules(self.tenant.tenant_id)
        cached = cache.get(key)
        if cached is not None:
            return cached
        try:
            rules = self.db.query(GuardrailRule).filter(
                GuardrailRule.is_active == True,
                GuardrailRule.tenant_id == self.tenant.tenant_id,
                ).order_by(GuardrailRule.priority).all()
            result = [
                {
                    "id":       r.id,
                    "name":     r.name,
                    "pattern":  r.pattern,
                    "action":   r.action,
                    "category": r.category,
                    "severity": r.severity,
                }
                for r in rules
            ]
            cache.set(key, result, ttl=300)
            return result
        except Exception as e:
            logger.warning(f"[loader] guardrail_rules 로드 실패: {e}")
            return []

    def load_blocked_keywords(self) -> list:
        key    = cache_key_keywords(self.tenant.tenant_id)
        cached = cache.get(key)
        if cached is not None:
            return cached
        try:
            keywords = self.db.query(BlockedKeyword).filter(
                BlockedKeyword.is_active == True,
                BlockedKeyword.tenant_id == self.tenant.tenant_id,
                ).all()
            result = [
                {
                    "keyword":    k.keyword,
                    "match_type": k.match_type,
                    "category":   k.category,
                }
                for k in keywords
            ]
            cache.set(key, result, ttl=300)
            return result
        except Exception as e:
            logger.warning(f"[loader] blocked_keywords 로드 실패: {e}")
            return []

    def get_category_threshold(self, thresholds: dict, category_id: Optional[str], default: float = None) -> float:
        if default is None:
            default = settings.STAGE3_HIGH_THRESHOLD
        if not category_id:
            return default
        return thresholds.get(category_id, default)

    def get_response_template(self, category_id: str) -> Optional[str]:
        try:
            tmpl = self.db.query(AIGuardTemplate).filter(
                AIGuardTemplate.tenant_id   == self.tenant.tenant_id,
                AIGuardTemplate.category_id == category_id,
                AIGuardTemplate.is_active   == True,
                ).first()
            if not tmpl:
                return None
            tmpl.use_count = (tmpl.use_count or 0) + 1
            self.db.commit()
            return tmpl.template_content
        except Exception as e:
            logger.warning(f"[loader] response_template 조회 실패: {e}")
            self.db.rollback()
            return None