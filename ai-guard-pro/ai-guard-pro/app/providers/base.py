from abc import ABC, abstractmethod
from typing import Optional, Tuple

class BaseProvider(ABC):

    @abstractmethod
    async def rewrite_prompt(self, message: str, prompt_template: str, context: str = "") -> Tuple[str, any]:
        """Refine the query"""
        pass

    @abstractmethod
    async def apply_guardrail(self, message: str, prompt_template: str) -> Tuple[str, any]:
        """Guardrail decision"""
        pass

    @abstractmethod
    async def get_embedding(self, text: str) -> list:
        """Generate a text embedding vector"""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass
