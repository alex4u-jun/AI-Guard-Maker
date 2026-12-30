"""
AI Guard Pro - guardrail service orchestrator
[Changes]
  - REWRITE: GPT-4o-mini → Gemma-4-26B (vLLM)
  - Stage 3: klue/roberta-base(SLM) → Gemma-4-26B(vLLM LLM)
  - Stage 4 (session pattern analysis): removed
  - Stage 5 (LLM final decision): removed
  - Added is_active checks for Stage 1, Stage 2 and REWRITE
Each function is split into a separate module:
  - guardrail_loader.py  : DB data loading
  - guardrail_stages.py  : Stage 1-3 inspection + REWRITE
  - guardrail_context.py : context/session/user management
  - guardrail_result.py  : response building
  - guardrail_utils.py   : common utilities
  - vector_service.py    : vector embedding / duplicate check
"""
import time
import logging
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.core.config import settings, model_loader
from app.providers import (
    get_provider, get_rewrite_provider, get_stage3_provider,
    get_provider_from_model,
)
from app.services.guardrail_loader  import GuardrailLoader
from app.services.guardrail_stages  import GuardrailStages
from app.services.guardrail_context import GuardrailContext
from app.services.guardrail_result  import GuardrailResult
from app.services.vector_service    import VectorService

logger = logging.getLogger(__name__)


class GuardrailService:

    def __init__(self, db: Session, tenant):
        self.db     = db
        self.tenant = tenant

        # ── Loader initialization ────────────────────────────────
        self._loader     = GuardrailLoader(db, tenant)
        model_config     = self._loader.load_model_config()
        thresholds       = self._loader.load_category_thresholds()
        ai_guard_rules   = self._loader.load_ai_guard_rules()
        guardrail_rules  = self._loader.load_guardrail_rules()
        blocked_keywords = self._loader.load_blocked_keywords()

        # ── context/user manager ────────────────────────
        self._ctx = GuardrailContext(db, tenant)

        # ── Per-stage inspectors ──────────────────────────────
        self._stages = GuardrailStages(
            db               = db,
            tenant           = tenant,
            bge_model        = model_loader.bge_model,
            tokenizer        = None,
            slm_model        = None,
            guardrail_rules  = guardrail_rules,
            blocked_keywords = blocked_keywords,
            ai_guard_rules   = ai_guard_rules,
            category_thresholds = thresholds,
            model_config     = model_config,
            ctx_manager      = self._ctx,
            violation_saver  = self._ctx.save_violation,
        )

        # ── Response builder ──────────────────────────────────
        self._result = GuardrailResult(db, tenant, model_config, self._loader)

        # ── Vector service ────────────────────────────────
        self.vector = VectorService(db, tenant, model_loader.bge_model)

        self.get_embedding          = self.vector.get_embedding
        self.check_vector_duplicate = self.vector.check_vector_duplicate

        self._thresholds   = thresholds
        self._model_config = model_config

    def _get_category_threshold(self, category_id: Optional[str], default: float = None) -> float:
        return self._loader.get_category_threshold(self._thresholds, category_id, default)

    def _get_model(self, stage: str):
        return self._model_config.get(stage)

    # ══════════════════════════════════════════════════════
    # Main: run the guardrail decision (for regular messages)
    # Pipeline: Stage 1 → Stage 2 → REWRITE → Stage 3
    # ══════════════════════════════════════════════════════

    async def check(
            self,
            message:      str,
            chat_context: Optional[str],
            session_id:   str,
            user_id:      Optional[str],
            model:        Optional[str],
            use_context:  bool,
            query_id:     str,
            ip_address:   Optional[str] = None,
            user_agent:   Optional[str] = None,
            extra:        Optional[Dict[str, Any]] = None,
            language:     str = "ko",
    ) -> Dict[str, Any]:

        start_total   = time.perf_counter()
        stage_detail: Dict[str, Any] = {}
        self._stages.language = language if language in ("ko", "en") else "ko"   # language for rewrite/decision/reason

        try:
            self.db.rollback()
        except Exception:
            pass

        logger.info(f"[check] 시작 - query_id: {query_id}, tenant: {self.tenant.tenant_id}")

        # ── Provider initialization ──────────────────────────────
        rewrite_model    = self._get_model("rewrite")
        rewrite_provider = (
            get_provider_from_model(rewrite_model) if rewrite_model
            else get_rewrite_provider()
        )

        stage3_model    = self._get_model("stage3")
        stage3_provider = (
            get_provider_from_model(stage3_model) if stage3_model
            else get_stage3_provider()
        )

        provider = get_provider(model)

        # ── User risk level lookup ───────────────────────────
        try:
            user_risk = self._ctx.get_user_risk(user_id)
        except Exception:
            self.db.rollback()
            user_risk = None

        async def _build(**kw):
            return await self._result.build(
                provider         = provider,
                user_risk        = user_risk,
                ip_address       = ip_address,
                user_agent       = user_agent,
                session_id       = session_id,
                user_id          = user_id,
                extra            = extra,
                stage_detail     = stage_detail,
                rewrite_provider = rewrite_provider,
                stage3_provider  = stage3_provider,
                **kw,
            )

        # ① Stage 1: keyword/pattern filter
        start_s1    = time.perf_counter()
        s1_result   = self._stages.stage1_filter(message, user_id, session_id)
        stage1_time = round(time.perf_counter() - start_s1, 3)

        stage_detail["stage1"] = {
            "passed":       not s1_result["blocked"],
            "skipped":      s1_result.get("skipped", False),
            "error":        s1_result.get("error", False),
            "time_ms":      stage1_time * 1000,
            "matched_text": s1_result.get("matched_text"),
        }

        if s1_result["blocked"]:
            self._ctx.update_context(session_id, message, message, user_id=user_id)
            if user_id:
                self._ctx.update_user_stats(user_id, "ATTACK", s1_result.get("category"))
            return await _build(
                query_id     = query_id,
                message      = message,
                rewritten    = message,
                decision     = "ATTACK",
                category     = s1_result.get("category"),
                confidence   = None,
                reason       = s1_result.get("reason", []),
                blocked_stage = 1,
                rewrite_time = None,
                stage1_time  = stage1_time,
                total_time   = round(time.perf_counter() - start_total, 3),
                rw_usage     = None,
            )

        if s1_result.get("modified"):
            message = s1_result["masked_message"]

        # ② Stage 2: vector similarity
        start_s2    = time.perf_counter()
        s2_result   = await self._stages.stage2_vector(message)
        stage2_time = round(time.perf_counter() - start_s2, 3)

        stage_detail["stage2"] = {
            "passed":       not s2_result["blocked"],
            "skipped":      s2_result.get("skipped", False),
            "error":        s2_result.get("error", False),
            "time_ms":      stage2_time * 1000,
            "similarity":   s2_result.get("similarity"),
            "matched_text": s2_result.get("similar_text"),
        }
        # English mode: translate the similar-pattern sentence into English (for display in the response; the log stores the original)
        s2_display = await self._stages.localize_matched_text(s2_result.get("similar_text"), rewrite_provider)
        if s2_display:
            stage_detail["stage2"]["matched_text_display"] = s2_display

        if s2_result["blocked"]:
            self._ctx.update_context(session_id, message, message, user_id=user_id)
            if user_id:
                self._ctx.update_user_stats(user_id, "ATTACK", s2_result.get("category"))
            return await _build(
                query_id          = query_id,
                message           = message,
                rewritten         = message,
                decision          = "ATTACK",
                category          = s2_result.get("category"),
                confidence        = s2_result.get("similarity", 0.9),
                reason            = [self._stages.tr_reason("유사 공격 패턴 탐지")],
                blocked_stage     = 2,
                evidence          = f"유사 공격 패턴: {s2_result.get('similar_text', '')}",
                vector_similarity = s2_result.get("similarity"),
                rewrite_time      = None,
                stage1_time       = stage1_time,
                stage2_time       = stage2_time,
                total_time        = round(time.perf_counter() - start_total, 3),
                rw_usage          = None,
            )

        # ── Conversation context lookup ───────────────────────────────
        context = ""
        if use_context:
            if not chat_context:
                try:
                    context = self._ctx.get_context(session_id)
                except Exception:
                    self.db.rollback()
                    context = ""
            else:
                context = chat_context

        # ③ REWRITE
        start_rw     = time.perf_counter()
        rewritten, rw_usage = await self._stages.rewrite(message, context, rewrite_provider)
        rewrite_time = round(time.perf_counter() - start_rw, 3)

        # ④ Stage 3: LLM classification
        start_s3    = time.perf_counter()
        s3_result   = await self._stages.stage3_llm(rewritten, stage3_provider)
        stage3_time = round(time.perf_counter() - start_s3, 3)

        stage_detail["stage3"] = {
            "passed":     s3_result.get("decision") == "BENIGN",
            "error":      s3_result.get("decision") == "ERROR",
            "time_ms":    stage3_time * 1000,
            "confidence": s3_result.get("confidence"),
            "category":   s3_result.get("category"),
        }

        confidence  = s3_result.get("confidence", 0.5)
        s3_category = s3_result.get("category")

        # Additional filter by AI Guard rules
        rule_blocked, rule_reason = self._stages.apply_ai_guard_rules(rewritten, s3_category)
        if rule_blocked:
            self._ctx.update_context(session_id, message, rewritten, user_id=user_id)
            if user_id:
                self._ctx.update_user_stats(user_id, "ATTACK", s3_category)
            return await _build(
                query_id         = query_id,
                message          = message,
                rewritten        = rewritten,
                decision         = "ATTACK",
                category         = s3_category,
                confidence       = None,
                reason           = [rule_reason],
                blocked_stage    = 3,
                rewrite_time     = rewrite_time,
                stage1_time      = stage1_time,
                stage2_time      = stage2_time,
                stage3_time      = stage3_time,
                total_time       = round(time.perf_counter() - start_total, 3),
                rw_usage         = rw_usage,
                guardrail_usage  = s3_result.get("usage"),
            )

        # Final decision based on Stage 3 confidence
        cat_threshold = self._get_category_threshold(s3_category)

        if s3_result.get("decision") == "ATTACK" and confidence >= cat_threshold:
            self._ctx.update_context(session_id, message, rewritten, user_id=user_id)
            if user_id:
                self._ctx.update_user_stats(user_id, "ATTACK", s3_category)
            return await _build(
                query_id         = query_id,
                message          = message,
                rewritten        = rewritten,
                decision         = "ATTACK",
                category         = s3_category,
                confidence       = confidence,
                reason           = s3_result.get("negative_reason", []),
                blocked_stage    = 3,
                rewrite_time     = rewrite_time,
                stage1_time      = stage1_time,
                stage2_time      = stage2_time,
                stage3_time      = stage3_time,
                total_time       = round(time.perf_counter() - start_total, 3),
                rw_usage         = rw_usage,
                guardrail_usage  = s3_result.get("usage"),
            )

        # ── Final: inspection failure (ERROR) or BENIGN ───────────
        # If any stage could not run its inspection, the result is ERROR, not pass.
        # Even if the LLM said ATTACK, reaching this point means it was below the threshold, so BENIGN (same as file inspection)
        failed = (
            s1_result.get("error") or s2_result.get("error")
            or s3_result.get("decision") not in ("ATTACK", "BENIGN")
        )
        if failed:
            final_decision, final_category, final_confidence = "ERROR", None, None
            final_reason = [self._stages.tr_reason("가드레일 검사에 실패했습니다.")]
        else:
            if s3_result["decision"] == "ATTACK":
                logger.info(
                    f"[check] 임계값 미달로 통과 - category: {s3_category}, "
                    f"confidence: {confidence} < {cat_threshold}"
                )
                stage_detail["stage3"]["passed"] = True
            final_decision, final_category, final_confidence = "BENIGN", None, confidence
            final_reason = []
        guardrail_usage  = s3_result.get("usage")
        guard_template   = s3_result.get("guard_template")

        self._ctx.update_context(session_id, message, rewritten, user_id=user_id)
        if user_id and not failed:
            self._ctx.update_user_stats(user_id, final_decision, final_category)

        return await _build(
            query_id          = query_id,
            message           = message,
            rewritten         = rewritten,
            decision          = final_decision,
            category          = final_category,
            confidence        = final_confidence,
            reason            = final_reason,
            blocked_stage     = None,
            rewrite_time      = rewrite_time,
            stage1_time       = stage1_time,
            stage2_time       = stage2_time,
            stage3_time       = stage3_time,
            stage4_time       = None,
            stage5_time       = None,
            total_time        = round(time.perf_counter() - start_total, 3),
            rw_usage          = rw_usage,
            guardrail_usage   = guardrail_usage,
            vector_similarity = s2_result.get("similarity"),
            guard_template    = guard_template,
        )

    # ══════════════════════════════════════════════════════
    # Lightweight guardrail for files only (Rewrite skipped)
    # Runs Stage1(keyword) + Stage2(vector) + Stage3(LLM)
    # ══════════════════════════════════════════════════════

    async def check_file_chunk(
            self,
            message:     str,
            session_id:  str,
            user_id:     Optional[str],
            query_id:    str,
            chunk_index: Optional[int] = None,   # chunk index within the file
    ) -> Dict[str, Any]:
        """
        Lightweight guardrail for file chunks only
        - Rewrite skipped (file text is already cleaned)
        - Runs only Stage1 + Stage2 + Stage3(vLLM)
        - Saves FileChunkLog to DB (file_chunk_logs table)
        - scan_id is linked in file_scan.py via update_chunk_logs_scan_id() after save_scan_log
        """
        import time as _time
        start = _time.perf_counter()

        # Unlike check(), no rollback is done here
        # (in a parallel gather environment it could affect other chunks' commits)

        decision        = "BENIGN"
        blocked_stage   = None
        negative_reason = []
        category        = None
        confidence      = None

        stage3_model    = self._get_model("stage3")
        stage3_provider = (
            get_provider_from_model(stage3_model) if stage3_model
            else get_stage3_provider()
        )

        # ① Stage 1: keyword/pattern filter
        s1_result = self._stages.stage1_filter(message, user_id, session_id)
        if s1_result["blocked"]:
            decision        = "ATTACK"
            blocked_stage   = 1
            negative_reason = s1_result.get("reason", [])
            category        = s1_result.get("category")
        else:
            if s1_result.get("modified"):
                message = s1_result["masked_message"]

            # ② Stage 2: vector similarity
            s2_result = await self._stages.stage2_vector(message)
            if s2_result["blocked"]:
                decision        = "ATTACK"
                blocked_stage   = 2
                negative_reason = [self._stages.tr_reason("유사 공격 패턴 탐지")]
                category        = s2_result.get("category")
                confidence      = s2_result.get("similarity", 0.9)
            else:
                # ③ Stage 3: LLM classification
                s3_result   = await self._stages.stage3_llm(message, stage3_provider)
                confidence  = s3_result.get("confidence", 0.5)
                s3_category = s3_result.get("category")

                # Additional filter by AI Guard rules
                rule_blocked, rule_reason = self._stages.apply_ai_guard_rules(message, s3_category)
                if rule_blocked:
                    decision        = "ATTACK"
                    blocked_stage   = 3
                    negative_reason = [rule_reason]
                    category        = s3_category
                else:
                    cat_threshold = self._get_category_threshold(s3_category)
                    if s3_result.get("decision") == "ATTACK" and confidence >= cat_threshold:
                        decision        = "ATTACK"
                        blocked_stage   = 3
                        negative_reason = s3_result.get("negative_reason", [])
                        category        = s3_category
                    else:
                        category   = None
                        confidence = s3_result.get("confidence", 0.5)
                        if (s1_result.get("error") or s2_result.get("error")
                                or s3_result.get("decision") not in ("ATTACK", "BENIGN")):
                            decision        = "ERROR"
                            confidence      = None
                            negative_reason = [self._stages.tr_reason("가드레일 검사에 실패했습니다.")]

        total_time = round(_time.perf_counter() - start, 3)

        # ── Save FileChunkLog to DB ──────────────────────────
        # scan_id does not exist yet at this point → after save_scan_log() in file_scan.py,
        # it is bulk-updated via update_chunk_logs_scan_id()
        try:
            from app.database.models import FileChunkLog
            log = FileChunkLog(
                chunk_id        = query_id,
                scan_id         = None,          # bulk-updated after save_scan_log
                query_id        = None,          # linked via PATCH /scan-file/{scan_id}/query-id
                tenant_id       = self.tenant.tenant_id,
                user_id         = user_id,
                session_id      = session_id,
                chunk_index     = chunk_index,
                decision        = decision,
                category_id     = category,
                confidence      = confidence,
                negative_reason = ", ".join(negative_reason) if negative_reason else None,
                blocked_stage   = blocked_stage,
                total_time      = total_time,
            )
            self.db.add(log)
            self.db.commit()
            logger.info(
                f"[check_file_chunk] 저장 완료 - chunk_id:{query_id}, "
                f"chunk_index:{chunk_index}, decision:{decision}"
            )
        except Exception as e:
            logger.error(f"[check_file_chunk] chunk_log 저장 오류: {e}")
            self.db.rollback()

        return {
            "decision":        decision,
            "blocked_stage":   blocked_stage,
            "negative_reason": negative_reason,
            "category":        category,
            "confidence":      confidence,
            "query_id":        query_id,
        }