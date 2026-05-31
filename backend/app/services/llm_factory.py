from app.config import Settings, resolved_llm_provider
from app.services.gemini_llm_client import GeminiLLMClient
from app.services.llm_types import LLMClientProtocol
from app.services.openrouter_llm_client import OpenRouterLLMClient


def create_llm_client(
    settings: Settings,
    *,
    timeout_seconds: float,
) -> LLMClientProtocol:
    provider = resolved_llm_provider(settings)
    if provider == "openrouter":
        return OpenRouterLLMClient(
            api_key=settings.openrouter_api_key,
            timeout_seconds=timeout_seconds,
            base_url=settings.openrouter_base_url,
            app_url=settings.openrouter_app_url,
            app_name=settings.openrouter_app_name,
        )
    return GeminiLLMClient(
        api_key=settings.gemini_api_key,
        timeout_seconds=timeout_seconds,
    )
