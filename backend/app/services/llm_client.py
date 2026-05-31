"""Backward-compatible exports for LLM client types and Gemini client."""

from app.services.gemini_llm_client import GeminiLLMClient
from app.services.llm_factory import create_llm_client
from app.services.llm_types import LLMClientProtocol, ParsedCompletion

# Legacy alias used in tests and type hints.
LLMClient = GeminiLLMClient

__all__ = [
    "LLMClient",
    "LLMClientProtocol",
    "GeminiLLMClient",
    "ParsedCompletion",
    "create_llm_client",
]
