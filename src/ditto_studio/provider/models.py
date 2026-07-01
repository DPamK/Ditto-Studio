"""Provider data models used by Ditto Studio."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ProviderType = Literal["openai", "anthropic", "openai_compatible"]
MessageRole = Literal["system", "user", "assistant", "tool"]
FinishReason = Literal[
    "stop",
    "length",
    "tool_calls",
    "content_filter",
    "error",
    "unknown",
]
StreamEventType = Literal[
    "message_start",
    "content_delta",
    "reasoning_delta",
    "tool_call_start",
    "tool_call_delta",
    "tool_call_end",
    "message_end",
    "usage",
    "error",
]


class ProviderProfile(BaseModel):
    """Connection settings for a concrete provider endpoint/account."""

    model_config = ConfigDict(extra="allow")

    name: str
    type: ProviderType
    api_key: str | None = None
    base_url: str | None = None
    headers: dict[str, str] = Field(default_factory=dict)
    timeout: float | None = None
    extra: dict[str, Any] = Field(default_factory=dict)
    is_local: bool = False


class ProviderCapabilities(BaseModel):
    """Provider-level capability flags."""

    chat: bool = True
    streaming: bool = True
    tool_calling: bool = False
    vision: bool = False
    structured_output: bool = False
    json_mode: bool = False
    embeddings: bool = False
    audio_input: bool = False
    audio_output: bool = False
    reasoning_effort: bool = False
    system_message: bool = True
    parallel_tool_calls: bool = False


class ModelCapabilities(ProviderCapabilities):
    """Model-level capability flags.

    These may narrow or extend provider-level defaults.
    """


class ModelProfile(BaseModel):
    """Description of a concrete model under a provider profile."""

    name: str
    provider: str
    model: str
    context_window: int | None = None
    capabilities: ModelCapabilities = Field(default_factory=ModelCapabilities)
    default_parameters: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MessagePart(BaseModel):
    """A typed part inside a chat message."""

    type: Literal["text", "image", "tool_call", "tool_result", "reasoning"]
    text: str | None = None
    image_url: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class ChatMessage(BaseModel):
    """A normalized chat message."""

    role: MessageRole
    content: str | list[MessagePart] | None = None
    name: str | None = None
    tool_call_id: str | None = None
    tool_calls: list[dict[str, Any]] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReasoningConfig(BaseModel):
    """Reasoning-related request options."""

    effort: str | None = None
    max_tokens: int | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    """Provider-independent chat request."""

    model: str
    messages: list[ChatMessage]
    tools: list[dict[str, Any]] | None = None
    tool_choice: str | dict[str, Any] | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    stream: bool = False
    response_format: dict[str, Any] | None = None
    reasoning: ReasoningConfig | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    """A normalized model-requested tool call."""

    id: str
    name: str
    arguments: dict[str, Any] | None = None
    raw_arguments: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Usage(BaseModel):
    """Token usage returned by a provider."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    """Provider-independent chat response."""

    id: str | None = None
    model: str
    content: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    finish_reason: FinishReason = "unknown"
    usage: Usage | None = None
    reasoning_content: str | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


class StreamEvent(BaseModel):
    """Provider-independent stream event."""

    type: StreamEventType
    delta: str | None = None
    tool_call: ToolCall | None = None
    usage: Usage | None = None
    error: str | None = None
    finish_reason: FinishReason | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)
