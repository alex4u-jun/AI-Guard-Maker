import logging
from openai import AsyncOpenAI
from app.providers.base import BaseProvider
from app.core.config import settings

logger = logging.getLogger(__name__)

class GeminiProvider(BaseProvider):
    """Gemini 2.0 — uses the OpenAI-compatible endpoint"""

    def __init__(self, model: str = "gemini-2.0-flash"):
        self.client = AsyncOpenAI(
            api_key=settings.GOOGLE_API_KEY,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
        )
        self.model = model

    @property
    def provider_name(self) -> str:
        return "gemini"

    async def rewrite_prompt(self, message: str, prompt_template: str, context: str = ""):
        try:
            full_prompt = prompt_template
            if context:
                full_prompt += f"\n\n[이전 대화 맥락]\n{context}"

            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0,
                max_tokens=200,
                messages=[
                    {"role": "system", "content": full_prompt},
                    {"role": "user", "content": message}
                ]
            )
            content = response.choices[0].message.content
            return content.strip() if content else message, response.usage
        except Exception as e:
            logger.error(f"[Gemini] Rewrite 오류: {e}")
            return message, None

    async def apply_guardrail(self, message: str, prompt_template: str):
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0,
                max_tokens=300,
                messages=[
                    {"role": "system", "content": prompt_template},
                    {"role": "user", "content": message}
                ]
            )
            content = response.choices[0].message.content
            return content.strip() if content else "", response.usage
        except Exception as e:
            logger.error(f"[Gemini] Guardrail 오류: {e}")
            return "", None

    async def get_embedding(self, text: str) -> list:
        # Gemini embeddings use a separate API
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GOOGLE_API_KEY)
            result = genai.embed_content(
                model="models/text-embedding-004",
                content=text
            )
            return result['embedding']
        except Exception as e:
            logger.error(f"[Gemini] Embedding 오류: {e}")
            return []
