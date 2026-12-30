"""
vLLM Provider - OpenAI-compatible API (local vLLM server, e.g. Gemma-4-26B)
base_url is read from DB ai_guard_models.model_path and injected
"""
import logging
from openai import AsyncOpenAI
from app.providers.base import BaseProvider
from app.core.config import settings

logger = logging.getLogger(__name__)


class VLLMProvider(BaseProvider):

    def __init__(self, model: str = None, base_url: str = None):
        self.base_url = base_url or settings.VLLM_BASE_URL
        self.model    = model    or settings.VLLM_MODEL
        self.client   = AsyncOpenAI(
            api_key  = "vllm",          # vLLM needs no authentication → dummy value
            base_url = self.base_url,
            timeout     = 60,           # so we do not wait forever if the server hangs
            max_retries = 0,            # retry happens only once, in stage3_llm
        )
        logger.info(f"[VLLMProvider] 초기화 - base_url={self.base_url}, model={self.model}")

    @property
    def provider_name(self) -> str:
        return "vllm"

    # ── REWRITE ──────────────────────────────────────────
    async def rewrite_prompt(self, message: str, prompt_template: str, context: str = ""):
        try:
            full_prompt = prompt_template
            if context:
                full_prompt += f"\n\n[이전 대화 맥락]\n{context}"

            response = await self.client.chat.completions.create(
                model       = self.model,
                temperature = 0,
                max_tokens  = 300,
                messages    = [
                    {"role": "system", "content": full_prompt},
                    {"role": "user",   "content": message},
                ],
            )
            content = response.choices[0].message.content
            usage   = response.usage
            logger.debug(f"[VLLMProvider] rewrite 완료 - usage={usage}")
            return content.strip() if content else message, usage

        except Exception as e:
            logger.error(f"[VLLMProvider] rewrite_prompt 오류: {e}")
            return message, None

    # ── Stage 3 guardrail decision ──────────────────────────────
    async def apply_guardrail(self, message: str, prompt_template: str):
        try:
            response = await self.client.chat.completions.create(
                model       = self.model,
                temperature = 0,
                max_tokens  = 300,
                messages    = [
                    {"role": "system", "content": prompt_template},
                    {"role": "user",   "content": message},
                ],
            )
            content = response.choices[0].message.content
            usage   = response.usage
            logger.debug(f"[VLLMProvider] apply_guardrail 완료 - usage={usage}")
            return content.strip() if content else "", usage

        except Exception as e:
            logger.error(f"[VLLMProvider] apply_guardrail 오류: {e}")
            return "", None

    # ── Embedding (vLLM does not support embeddings → returns an empty list) ───
    async def get_embedding(self, text: str) -> list:
        logger.warning("[VLLMProvider] get_embedding 미지원 - 빈 리스트 반환")
        return []
