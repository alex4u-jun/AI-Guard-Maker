"""
Guardrail response building and query log saving
[Changes]
  - stage4_time, stage5_time → set to None (DB columns kept, unused)
  - stage5_provider → changed to stage3_provider
  - stage_detail entries related to stage5_llm fixed to SKIP
  - guardrail_cost: calculated based on stage3
"""
import logging
from sqlalchemy.orm import Session

from app.database.models import AIGuardQueryLog

logger = logging.getLogger(__name__)


class GuardrailResult:

    def __init__(self, db: Session, tenant, model_config: dict, loader):
        self.db            = db
        self.tenant        = tenant
        self._model_config = model_config
        self._loader       = loader

    def _get_model(self, stage: str):
        return self._model_config.get(stage)

    def _cost(self, usage, stage=None):
        if not usage:
            return 0.0
        m  = self._get_model(stage) if stage else None
        ip = (m["input_price"]  if isinstance(m, dict) else float(m.input_price  or 0)) if m else 0.0
        op = (m["output_price"] if isinstance(m, dict) else float(m.output_price or 0)) if m else 0.0
        it = getattr(usage, "prompt_tokens",     0) or getattr(usage, "input_tokens",  0) or 0
        ot = getattr(usage, "completion_tokens", 0) or getattr(usage, "output_tokens", 0) or 0
        return round((it / 1000 * ip) + (ot / 1000 * op), 8)

    def _tok(self, usage, k_oa, k_cl):
        if not usage:
            return 0
        return getattr(usage, k_oa, 0) or getattr(usage, k_cl, 0) or 0

    def _format_stage_detail(self, stage_detail: dict) -> dict:
        def _stage_status(key: str) -> str:
            if key not in stage_detail:
                return "SKIP"
            info = stage_detail[key]
            # Deactivated (skipped) stage
            if info.get("skipped"):
                return "SKIP"
            if info.get("error"):
                return "ERROR"
            return "PASS" if info.get("passed") else "BLOCK"

        return {
            "stage1_rule": {
                "status": _stage_status("stage1"),
                "score":  0,
                "reason": (
                    f"탐지: {stage_detail.get('stage1', {}).get('matched_text')}"
                    if stage_detail.get("stage1", {}).get("matched_text")
                    else "특이사항 없음"
                ),
            },
            "stage2_vector": {
                "status": _stage_status("stage2"),
                "score":  round(stage_detail.get("stage2", {}).get("similarity") or 0, 4),
                "reason": (
                    f"유사 패턴: {stage_detail.get('stage2', {}).get('matched_text')}"
                    if stage_detail.get("stage2", {}).get("matched_text")
                    else "특이사항 없음"
                ),
            },
            "stage3_llm": {
                "status": _stage_status("stage3"),
                "score":  round(stage_detail.get("stage3", {}).get("confidence") or 0, 4),
                "reason": (
                    "검사 실패" if stage_detail.get("stage3", {}).get("error")
                    else f"분류: {stage_detail.get('stage3', {}).get('category') or '정상'}"
                    if "stage3" in stage_detail
                    else "특이사항 없음"
                ),
            },
            # Stage 4 and Stage 5 removed → fixed to SKIP
            "stage4_session": {
                "status": "SKIP",
                "score":  0,
                "reason": "4단계(세션 패턴) 제거됨",
            },
            "stage5_llm": {
                "status": "SKIP",
                "score":  0,
                "reason": "5단계(LLM 최종 판단) 제거됨",
            },
        }

    async def build(self, **kw) -> dict:
        stage_detail = kw.get("stage_detail", {})
        formatted    = self._format_stage_detail(stage_detail)

        # stage_details for the response: in English mode, if a translated similar pattern exists, replace with it (the DB log keeps the original)
        response_stages = formatted
        s2_display = (stage_detail.get("stage2") or {}).get("matched_text_display")
        if s2_display:
            response_stages = {
                **formatted,
                "stage2_vector": {**formatted["stage2_vector"], "reason": f"유사 패턴: {s2_display}"},
            }

        rw = kw.get("rw_usage")
        gr = kw.get("guardrail_usage")
        rp = kw.get("rewrite_provider")
        s3p = kw.get("stage3_provider")      # stage5_provider → stage3_provider

        try:
            extra_val = kw.get("extra")
            extra_val = extra_val if isinstance(extra_val, dict) and extra_val else None

            log = AIGuardQueryLog(
                query_id         = kw.get("query_id"),
                tenant_id        = self.tenant.tenant_id,
                user_id          = kw.get("user_id"),
                session_id       = kw.get("session_id"),
                original_query   = kw.get("message"),
                rewritten_query  = kw.get("rewritten"),
                decision         = kw.get("decision", "BENIGN"),
                category_id      = kw.get("category"),
                confidence       = kw.get("confidence"),
                negative_reason  = (
                    ", ".join(kw.get("reason", []))
                    if isinstance(kw.get("reason"), list)
                    else kw.get("reason")
                ),
                blocked_stage    = kw.get("blocked_stage"),
                stage_detail     = formatted,
                evidence         = kw.get("evidence"),
                vector_similarity = kw.get("vector_similarity"),
                rewrite_time     = kw.get("rewrite_time"),
                stage1_time      = kw.get("stage1_time"),
                stage2_time      = kw.get("stage2_time"),
                stage3_time      = kw.get("stage3_time"),
                stage4_time      = None,   # Stage 4 removed
                stage5_time      = None,   # Stage 5 removed
                guardrail_time   = kw.get("stage3_time"),   # based on Stage 3
                total_time       = kw.get("total_time", 0),
                rewrite_input_tokens    = self._tok(rw, "prompt_tokens",     "input_tokens"),
                rewrite_output_tokens   = self._tok(rw, "completion_tokens", "output_tokens"),
                guardrail_input_tokens  = self._tok(gr, "prompt_tokens",     "input_tokens"),
                guardrail_output_tokens = self._tok(gr, "completion_tokens", "output_tokens"),
                rewrite_cost     = self._cost(rw, "rewrite"),
                guardrail_cost   = self._cost(gr, "stage3"),   # stage5 → stage3
                total_cost       = round(
                    self._cost(rw, "rewrite") + self._cost(gr, "stage3"), 8
                ),
                model_name       = "|".join(filter(None, [
                    getattr(rp,  "model", None),
                    getattr(s3p, "model", None),
                ])),
                user_risk_score  = (
                    kw.get("user_risk", {}).get("risk_score")
                    if kw.get("user_risk") else None
                ),
                ip_address       = kw.get("ip_address"),
                user_agent       = kw.get("user_agent"),
                guard_template   = kw.get("guard_template"),
                response_type    = {"ATTACK": "block", "ERROR": "error"}.get(kw.get("decision"), "pass"),
            )

            if extra_val is not None:
                log.extra = extra_val

            self.db.add(log)
            self.db.commit()

        except Exception as e:
            logger.error(f"[query_log] 저장 오류: {e}")
            self.db.rollback()

        conf = kw.get("confidence")

        # Look up the response template on ATTACK
        response_message = None
        if kw.get("decision") == "ATTACK" and kw.get("category"):
            response_message = self._loader.get_response_template(kw.get("category"))

        return {
            "query_id":         kw.get("query_id"),
            "decision":         kw.get("decision", "BENIGN"),
            "category":         kw.get("category"),
            "confidence":       conf,
            "rewritten_query":  kw.get("rewritten"),
            "negative_reason":  kw.get("reason", []),
            "blocked_stage":    kw.get("blocked_stage"),
            "response_message": response_message,
            "extra":            kw.get("extra"),
            "xai": {
                "evidence":   kw.get("evidence"),
                "risk_level": (
                    None if kw.get("decision") == "ERROR"
                    else "높음" if conf and conf >= 0.9
                    else "중간" if conf and conf >= 0.7
                    else "낮음"
                ),
            },
            "user_risk":  kw.get("user_risk"),
            "performance": {
                "stage1_time":  kw.get("stage1_time"),
                "stage2_time":  kw.get("stage2_time"),
                "stage3_time":  kw.get("stage3_time"),
                "stage4_time":  None,   # Stage 4 removed
                "stage5_time":  None,   # Stage 5 removed
                "rewrite_time": kw.get("rewrite_time"),
                "total_time":   kw.get("total_time", 0),
            },
            "stage_details": response_stages,
            "model_used":    kw.get("provider").provider_name if kw.get("provider") else None,
            "tenant_id":     self.tenant.tenant_id,
        }
