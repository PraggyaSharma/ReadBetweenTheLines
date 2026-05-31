class LLMQuotaError(Exception):
    """Raised when the LLM provider returns quota / rate-limit errors (HTTP 429)."""

    def __init__(
        self,
        message: str,
        *,
        retry_after_seconds: int | None = None,
    ) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds
