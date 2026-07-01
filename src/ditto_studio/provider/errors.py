"""Provider error normalization."""

from __future__ import annotations

from typing import Any, Literal

ProviderErrorType = Literal[
    "authentication_error",
    "permission_error",
    "rate_limit_error",
    "quota_error",
    "timeout_error",
    "network_error",
    "server_error",
    "context_length_error",
    "invalid_request_error",
    "safety_error",
    "unknown_error",
]


class ProviderError(Exception):
    """A normalized provider exception.

    The runtime/model-router layer can use these fields to decide retry,
    fallback, cooldown, or user-facing behavior.
    """

    def __init__(
        self,
        message: str,
        *,
        provider: str,
        model: str | None = None,
        status_code: int | None = None,
        error_type: ProviderErrorType = "unknown_error",
        error_code: str | None = None,
        retry_after_seconds: float | None = None,
        is_retryable: bool = False,
        is_auth_error: bool = False,
        is_rate_limit: bool = False,
        is_context_length_error: bool = False,
        raw_error: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.model = model
        self.status_code = status_code
        self.error_type = error_type
        self.error_code = error_code
        self.retry_after_seconds = retry_after_seconds
        self.is_retryable = is_retryable
        self.is_auth_error = is_auth_error
        self.is_rate_limit = is_rate_limit
        self.is_context_length_error = is_context_length_error
        self.raw_error = raw_error

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable representation without assuming raw_error is safe."""

        return {
            "message": self.message,
            "provider": self.provider,
            "model": self.model,
            "status_code": self.status_code,
            "error_type": self.error_type,
            "error_code": self.error_code,
            "retry_after_seconds": self.retry_after_seconds,
            "is_retryable": self.is_retryable,
            "is_auth_error": self.is_auth_error,
            "is_rate_limit": self.is_rate_limit,
            "is_context_length_error": self.is_context_length_error,
        }


def classify_provider_error(
    *,
    status_code: int | None,
    message: str,
    error_type: str | None = None,
    error_code: str | None = None,
) -> tuple[ProviderErrorType, bool, bool, bool, bool]:
    """Classify an error into normalized flags.

    Returns ``(type, retryable, auth_error, rate_limit, context_length_error)``.
    """

    lower = f"{message} {error_type or ''} {error_code or ''}".lower()

    if status_code == 401:
        return "authentication_error", False, True, False, False
    if status_code == 403:
        return "permission_error", False, False, False, False
    if status_code == 429:
        return "rate_limit_error", True, False, True, False
    if status_code is not None and status_code >= 500:
        return "server_error", True, False, False, False
    if "timeout" in lower or "timed out" in lower:
        return "timeout_error", True, False, False, False
    if "connection" in lower or "network" in lower:
        return "network_error", True, False, False, False
    if "context" in lower and ("length" in lower or "window" in lower):
        return "context_length_error", False, False, False, True
    if "quota" in lower or "insufficient_quota" in lower:
        return "quota_error", False, False, False, False
    if "safety" in lower or "content_filter" in lower:
        return "safety_error", False, False, False, False
    if status_code is not None and 400 <= status_code < 500:
        return "invalid_request_error", False, False, False, False

    return "unknown_error", False, False, False, False
