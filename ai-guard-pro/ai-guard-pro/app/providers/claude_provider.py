import logging
import anthropic
from app.providers.base import BaseProvider
from app.core.config import settings

logger = logging.getLogger(__name__)

class ClaudeProvider(BaseProvider):

    def __init__(self, model: str = "claude-3-5-haiku-20241022"):
        self.client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = model

    @property
    def provider_name(self) -> str:
        return "claude"

    async def rewrite_prompt(self, message: str, prompt_template: str, context: str = ""):
        try:
            full_prompt = prompt_template
            if context:
                full_prompt += f"\n\n[이전 대화 맥락]\n{context}"

            response = await self.client.messages.create(
                model=self.model,
                max_tokens=200,
                system=full_prompt,
                messages=[{"role": "user", "content": message}]
            )
            content = response.content[0].text
            return content.strip() if content else message, response.usage
        except Exception as e:
            logger.error(f"[Claude] Rewrite 오류: {e}")
            return message, None

    async def apply_guardrail(self, message: str, prompt_template: str):
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=300,
                system=prompt_template,
                messages=[{"role": "user", "content": message}]
            )
            content = response.content[0].text
            return content.strip() if content else "", response.usage
        except Exception as e:
            logger.error(f"[Claude] Guardrail 오류: {e}")
            return "", None

    async def get_embedding(self, text: str) -> list:
        # Claude does not support embeddings → use OpenAI embeddings
        from app.providers.openai_provider import OpenAIProvider
        return await OpenAIProvider().get_embedding(text)
