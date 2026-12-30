from app.core.config import settings
from app.providers.base import BaseProvider


def get_provider(model: str = None) -> BaseProvider:
    """
    Select the provider from the model parameter
    If model is not given, use the Ollama default
    """
    m = (model or "").lower()

    if "gpt" in m or "openai" in m:
        from app.providers.openai_provider import OpenAIProvider
        return OpenAIProvider(model=model)

    if "gemini" in m or "google" in m:
        from app.providers.gemini_provider import GeminiProvider
        return GeminiProvider(model=model)

    if "claude" in m or "anthropic" in m:
        from app.providers.claude_provider import ClaudeProvider
        return ClaudeProvider(model=model)

    # Ollama (gemma, llama, mistral, etc.)
    from app.providers.ollama_provider import OllamaProvider
    return OllamaProvider(model=model)


def get_rewrite_provider() -> BaseProvider:
    """Provider dedicated to REWRITE (fixed from env; fallback when there is no DB model setting)"""
    provider = settings.REWRITE_PROVIDER.lower()
    model    = settings.REWRITE_MODEL

    if provider == "vllm":
        from app.providers.vllm_provider import VLLMProvider
        return VLLMProvider(model=model, base_url=settings.VLLM_BASE_URL)
    if provider == "openai":
        from app.providers.openai_provider import OpenAIProvider
        return OpenAIProvider(model=model)
    if provider == "gemini":
        from app.providers.gemini_provider import GeminiProvider
        return GeminiProvider(model=model)
    if provider == "claude":
        from app.providers.claude_provider import ClaudeProvider
        return ClaudeProvider(model=model)
    if provider == "ollama":
        from app.providers.ollama_provider import OllamaProvider
        return OllamaProvider(model=model)

    # default: vllm
    from app.providers.vllm_provider import VLLMProvider
    return VLLMProvider()


def get_stage3_provider() -> BaseProvider:
    """Provider dedicated to the Stage 3 LLM (fixed from env; fallback when there is no DB model setting)"""
    from app.providers.vllm_provider import VLLMProvider
    return VLLMProvider()


def get_provider_from_model(model_obj) -> BaseProvider:
    """Create a provider from a DB model object (ORM or dict)"""
    if not model_obj:
        from app.providers.vllm_provider import VLLMProvider
        return VLLMProvider()

    # Handles both a cached dict and an ORM object
    if isinstance(model_obj, dict):
        provider   = model_obj.get("provider", "").lower()
        model      = model_obj.get("model_name", "")
        model_path = model_obj.get("model_path")
    else:
        provider   = (model_obj.provider   or "").lower()
        model      = model_obj.model_name  or ""
        model_path = model_obj.model_path

    # ── vLLM (local LLM, e.g. Gemma-4-26B) ──────────────────
    if provider == "vllm":
        from app.providers.vllm_provider import VLLMProvider
        return VLLMProvider(model=model, base_url=model_path)

    if provider == "openai":
        from app.providers.openai_provider import OpenAIProvider
        return OpenAIProvider(model=model)

    if provider == "gemini":
        from app.providers.gemini_provider import GeminiProvider
        return GeminiProvider(model=model)

    if provider == "claude":
        from app.providers.claude_provider import ClaudeProvider
        return ClaudeProvider(model=model)

    if provider == "ollama":
        from app.providers.ollama_provider import OllamaProvider
        return OllamaProvider(model=model)

    # local (SLM/embedding) → no LLM provider needed, default to vllm
    from app.providers.vllm_provider import VLLMProvider
    return VLLMProvider()
