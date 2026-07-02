"""Base interfaces for model providers.

Provider adapters are deliberately small: they execute one request against one
configured provider/model and normalize the result for the runtime layer. Model
group selection, fallback, retries, and circuit breaking belong above this
module.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from ditto_studio.provider.models import (
    ChatRequest,
    ChatResponse,
    ProviderCapabilities,
    StreamEvent,
)


class LLMProvider(ABC):
    """Abstract base class for all LLM provider adapters."""

    @abstractmethod
    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Execute a non-streaming chat request."""

    @abstractmethod
    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[StreamEvent]:
        """Execute a streaming chat request and yield normalized stream events."""

    @abstractmethod
    def get_capabilities(self) -> ProviderCapabilities:
        """Return provider-level capabilities."""

    @abstractmethod
    def validate_config(self) -> None:
        """Validate the provider profile used by this adapter."""

    @abstractmethod
    def normalize_error(self, error: Exception) -> Exception:
        """Convert a vendor-specific exception to a provider exception."""
