import logging
from openai import AsyncOpenAI
from app.providers.base import BaseProvider
from app.core.config import settings

logger = logging.getLogger(__name__)

class OllamaProvider(BaseProvider):

    def __init__(self, model: str = None):
        self.client = AsyncOpenAI(
            api_key="ollama",
            base_url=settings.OLLAMA_BASE_URL
        )
        self.model = model or settings.OLLAMA_GUARDRAIL_MODEL

    @property
    def provider_name(self) -> str:
        return "ollama"

    async def rewrite_prompt(self, message: str, prompt_template: str, context: str = ""):
        try:
            full_prompt = prompt_template
            if context:
                full_prompt += f"\n\n[이전 대화 맥락]\n{context}"

            response = await self.client.chat.completions.create(
                model=settings.OLLAMA_REWRITE_MODEL,
                temperature=0,
                max_tokens=200,
                messages=[
                    {"role": "system", "content": full_prompt},
                    {"role": "user", "content": message}
                ]
            )
            content = response.choices[0].message.content
            usage = response.usage
            return content.strip() if content else message, usage
        except Exception as e:
            logger.error(f"[Ollama] Rewrite 오류: {e}")
            return message, None

    async def apply_guardrail(self, message: str, prompt_template: str):
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0,
                max_tokens=200,
                messages=[
                    {"role": "system", "content": prompt_template},
                    {"role": "user", "content": message}
                ]
            )
            content = response.choices[0].message.content
            usage = response.usage
            return content.strip() if content else "", usage
        except Exception as e:
            logger.error(f"[Ollama] Guardrail 오류: {e}")
            return "", None

    async def get_embedding(self, text: str) -> list:
        try:
            # Ollama embedding (nomic-embed-text, etc.)
            response = await self.client.embeddings.create(
                model="nomic-embed-text",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"[Ollama] Embedding 오류: {e}")
            return []
