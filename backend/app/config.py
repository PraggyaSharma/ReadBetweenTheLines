from functools import lru_cache
from pathlib import Path
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _env_file() -> Path | None:
    root_env = _REPO_ROOT / ".env"
    if root_env.is_file():
        return root_env
    local_env = Path(".env")
    if local_env.is_file():
        return local_env
    return None


def normalize_database_url(url: str) -> str:
    """Accept postgres:// URLs from Render/Heroku and convert for asyncpg."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://") and "+asyncpg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_file(),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/hesaidsshesaid",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    llm_provider: str = Field(default="", alias="LLM_PROVIDER")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    openrouter_base_url: str = Field(
        default="https://openrouter.ai/api/v1",
        alias="OPENROUTER_BASE_URL",
    )
    openrouter_app_url: str = Field(default="http://localhost:3000", alias="OPENROUTER_APP_URL")
    openrouter_app_name: str = Field(default="Read Between the Lines", alias="OPENROUTER_APP_NAME")
    embedding_provider: str = Field(default="", alias="EMBEDDING_PROVIDER")
    embedding_model: str = Field(default="gemini-embedding-001", alias="EMBEDDING_MODEL")
    rag_enabled: bool = Field(default=True, alias="RAG_ENABLED")
    chroma_persist_dir: str = Field(default="./data/chroma", alias="CHROMA_PERSIST_DIR")
    cors_origins: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")
    rate_limit_requests: int = Field(default=5, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(default=60, alias="RATE_LIMIT_WINDOW_SECONDS")
    trust_proxy: bool = Field(default=False, alias="TRUST_PROXY")
    classifier_prompt_path: str = Field(
        default=str(_REPO_ROOT / "prompts" / "classifier" / "v1.txt"),
        alias="CLASSIFIER_PROMPT_PATH",
    )
    classifier_model: str = Field(default="gemini-2.5-flash", alias="CLASSIFIER_MODEL")
    classifier_timeout_seconds: float = Field(default=15.0, alias="CLASSIFIER_TIMEOUT_SECONDS")
    classifier_max_retries: int = Field(default=2, alias="CLASSIFIER_MAX_RETRIES")
    translator_subtext_lens_prompt_path: str = Field(
        default=str(_REPO_ROOT / "prompts" / "translator" / "subtext_lens" / "v1.txt"),
        alias="TRANSLATOR_SUBTEXT_LENS_PROMPT_PATH",
    )
    translator_brevity_bridge_prompt_path: str = Field(
        default=str(_REPO_ROOT / "prompts" / "translator" / "brevity_bridge" / "v1.txt"),
        alias="TRANSLATOR_BREVITY_BRIDGE_PROMPT_PATH",
    )
    translator_model: str = Field(default="gemini-2.5-flash", alias="TRANSLATOR_MODEL")
    translator_temperature: float = Field(default=0.4, alias="TRANSLATOR_TEMPERATURE")
    translator_timeout_seconds: float = Field(default=30.0, alias="TRANSLATOR_TIMEOUT_SECONDS")

    @model_validator(mode="after")
    def _normalize_urls(self) -> Self:
        self.database_url = normalize_database_url(self.database_url)
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


def resolved_llm_provider(settings: Settings | None = None) -> str:
    resolved = settings or get_settings()
    explicit = resolved.llm_provider.strip().lower()
    if explicit:
        return explicit
    if resolved.openrouter_api_key.strip():
        return "openrouter"
    return "gemini"


def resolved_embedding_provider(settings: Settings | None = None) -> str:
    resolved = settings or get_settings()
    explicit = resolved.embedding_provider.strip().lower()
    if explicit:
        return explicit
    if resolved.gemini_api_key.strip():
        return "gemini"
    if resolved.openrouter_api_key.strip():
        return "openrouter"
    return "gemini"


def require_llm_api_key(settings: Settings | None = None) -> tuple[str, str]:
    """Return (provider, api_key) or raise if missing (callers map to HTTP 503)."""
    resolved = settings or get_settings()
    provider = resolved_llm_provider(resolved)
    if provider == "openrouter":
        key = resolved.openrouter_api_key.strip()
        if not key:
            raise ValueError("OPENROUTER_API_KEY is not configured")
        return provider, key
    key = resolved.gemini_api_key.strip()
    if not key:
        raise ValueError("GEMINI_API_KEY is not configured")
    return provider, key


def require_embedding_api_key(settings: Settings | None = None) -> tuple[str, str]:
    """Return (provider, api_key) for RAG embeddings."""
    resolved = settings or get_settings()
    provider = resolved_embedding_provider(resolved)
    if provider == "openrouter":
        key = resolved.openrouter_api_key.strip()
        if not key:
            raise ValueError("OPENROUTER_API_KEY is not configured for embeddings")
        return provider, key
    key = resolved.gemini_api_key.strip()
    if not key:
        raise ValueError("GEMINI_API_KEY is not configured for embeddings")
    return provider, key


def require_gemini_api_key(settings: Settings | None = None) -> str:
    """Return the Gemini API key or raise if missing."""
    resolved = settings or get_settings()
    key = resolved.gemini_api_key.strip()
    if not key:
        raise ValueError("GEMINI_API_KEY is not configured")
    return key
