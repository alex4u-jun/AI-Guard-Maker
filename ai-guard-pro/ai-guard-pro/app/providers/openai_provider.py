import logging
from openai import AsyncOpenAI, AuthenticationError, APIConnectionError
from fastapi import HTTPException
from app.providers.base import BaseProvider
from app.core.config import settings

logger = logging.getLogger(__name__)

class OpenAIProvider(BaseProvider):

    def __init__(self, model: str = "gpt-4o-mini"):
        if not settings.OPENAI_API_KEY:
            raise HTTPException(status_code=500, detail="OPENAI_API_KEY가 설정되지 않았습니다.")
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = model

    @property
    def provider_name(self) -> str:
        return "openai"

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

        except AuthenticationError as e:
            logger.error(f"[OpenAI] API 키 오류: {e}")
            raise HTTPException(status_code=500, detail="OpenAI API 키가 유효하지 않습니다.")
        except APIConnectionError as e:
            logger.error(f"[OpenAI] 연결 오류: {e}")
            raise HTTPException(status_code=500, detail="OpenAI 서버 연결 실패")
        except Exception as e:
            logger.error(f"[OpenAI] Rewrite 오류: {e}")
            raise HTTPException(status_code=500, detail=f"OpenAI Rewrite 오류: {str(e)}")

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

        except AuthenticationError as e:
            logger.error(f"[OpenAI] API 키 오류: {e}")
            raise HTTPException(status_code=500, detail="OpenAI API 키가 유효하지 않습니다.")
        except APIConnectionError as e:
            logger.error(f"[OpenAI] 연결 오류: {e}")
            raise HTTPException(status_code=500, detail="OpenAI 서버 연결 실패")
        except Exception as e:
            logger.error(f"[OpenAI] Guardrail 오류: {e}")
            raise HTTPException(status_code=500, detail=f"OpenAI Guardrail 오류: {str(e)}")

    async def get_embedding(self, text: str) -> list:
        try:
            response = await self.client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=text
            )
            return response.data[0].embedding

        except AuthenticationError as e:
            logger.error(f"[OpenAI] API 키 오류: {e}")
            raise HTTPException(status_code=500, detail="OpenAI API 키가 유효하지 않습니다.")
        except Exception as e:
            logger.error(f"[OpenAI] Embedding 오류: {e}")
            raise HTTPException(status_code=500, detail=f"OpenAI Embedding 오류: {str(e)}")