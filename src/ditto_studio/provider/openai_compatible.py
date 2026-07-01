"""OpenAI-compatible provider adapter."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from openai import AsyncOpenAI

from ditto_studio.provider.base import LLMProvider
from ditto_studio.provider.errors import ProviderError
from ditto_studio.provider.models import (
    ChatRequest,
    ChatResponse,
    ProviderCapabilities,
    ProviderProfile,
    StreamEvent,
)
from ditto_studio.provider.utils import (
    get_value,
    make_tool_call,
    normalize_finish_reason,
    normalize_usage,
    normalize_vendor_error,
    object_to_dict,
    openai_message_to_dict,
)


class OpenAICompatibleProvider(LLMProvider):
    """Adapter for providers exposing an OpenAI-compatible chat API."""

    def __init__(self, profile: ProviderProfile, *, client: AsyncOpenAI | None = None) -> None:
        self.profile = profile
        self._client = client or AsyncOpenAI(
            api_key=profile.api_key or "not-required",
            base_url=profile.base_url,
            default_headers=profile.headers or None,
            timeout=profile.timeout,
        )

    def validate_config(self) -> None:
        """Validate OpenAI-compatible configuration."""

        if not self.profile.base_url and self.profile.type == "openai_compatible":
            raise ProviderError(
                "OpenAI-compatible providers require base_url.",
                provider=self.profile.name,
                error_type="invalid_request_error",
            )
        if not self.profile.api_key:
            raise ProviderError(
                "Provider api_key is required. Use a placeholder for local servers if needed.",
                provider=self.profile.name,
                error_type="authentication_error",
                is_auth_error=True,
            )

    def get_capabilities(self) -> ProviderCapabilities:
        """Return conservative capabilities for OpenAI-compatible APIs."""

        return ProviderCapabilities(
            chat=True,
            streaming=True,
            tool_calling=True,
            vision=True,
            structured_output=True,
            json_mode=True,
            reasoning_effort=True,
            parallel_tool_calls=True,
        )

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Execute a non-streaming chat completion."""

        try:
            response = await self._client.chat.completions.create(
                **self._build_chat_payload(request, stream=False)
            )
        except Exception as error:  # noqa: BLE001 - normalize vendor errors.
            raise self.normalize_error_for_model(error, request.model) from error

        return self._parse_chat_response(response, request.model)

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[StreamEvent]:
        """Execute a streaming chat completion."""

        yield StreamEvent(type="message_start", raw_metadata={"model": request.model})
        try:
            stream = await self._client.chat.completions.create(
                **self._build_chat_payload(request, stream=True)
            )
            async for chunk in stream:
                for event in self._parse_stream_chunk(chunk):
                    yield event
        except Exception as error:  # noqa: BLE001 - normalize vendor errors.
            provider_error = self.normalize_error_for_model(error, request.model)
            yield StreamEvent(type="error", error=provider_error.message)
            raise provider_error from error

    def normalize_error(self, error: Exception) -> Exception:
        """Normalize a vendor error without model context."""

        return normalize_vendor_error(error, provider=self.profile.name)

    def normalize_error_for_model(self, error: Exception, model: str | None) -> ProviderError:
        """Normalize a vendor error with model context."""

        return normalize_vendor_error(error, provider=self.profile.name, model=model)

    def _build_chat_payload(self, request: ChatRequest, *, stream: bool) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [openai_message_to_dict(message) for message in request.messages],
            "stream": stream,
        }
        if request.tools is not None:
            payload["tools"] = request.tools
        if request.tool_choice is not None:
            payload["tool_choice"] = request.tool_choice
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.response_format is not None:
            payload["response_format"] = request.response_format
        if request.reasoning is not None:
            if request.reasoning.effort is not None:
                payload["reasoning_effort"] = request.reasoning.effort
            payload.update(request.reasoning.extra)
        if self.profile.extra:
            payload.update(self.profile.extra)
        return payload

    def _parse_chat_response(self, response: Any, requested_model: str) -> ChatResponse:
        choices = get_value(response, "choices", []) or []
        first_choice = choices[0] if choices else {}
        message = get_value(first_choice, "message", {}) or {}
        content = get_value(message, "content")
        tool_calls = self._parse_openai_tool_calls(get_value(message, "tool_calls", []) or [])
        reasoning_content = get_value(message, "reasoning_content")
        if reasoning_content is None:
            reasoning_content = get_value(message, "reasoning")

        usage = normalize_usage(get_value(response, "usage"))
        return ChatResponse(
            id=get_value(response, "id"),
            model=get_value(response, "model", requested_model) or requested_model,
            content=content,
            tool_calls=tool_calls,
            finish_reason=normalize_finish_reason(get_value(first_choice, "finish_reason")),
            usage=usage,
            reasoning_content=reasoning_content,
            raw_metadata=object_to_dict(response),
        )

    def _parse_openai_tool_calls(self, tool_calls: list[Any]) -> list:
        parsed = []
        for tool_call in tool_calls:
            function = get_value(tool_call, "function", {}) or {}
            parsed.append(
                make_tool_call(
                    id=get_value(tool_call, "id"),
                    name=get_value(function, "name"),
                    raw_arguments=get_value(function, "arguments"),
                    metadata=object_to_dict(tool_call),
                )
            )
        return parsed

    def _parse_stream_chunk(self, chunk: Any) -> list[StreamEvent]:
        events: list[StreamEvent] = []
        choices = get_value(chunk, "choices", []) or []
        for choice in choices:
            delta = get_value(choice, "delta", {}) or {}
            content_delta = get_value(delta, "content")
            if content_delta:
                events.append(
                    StreamEvent(
                        type="content_delta",
                        delta=content_delta,
                        raw_metadata=object_to_dict(chunk),
                    )
                )

            reasoning_delta = get_value(delta, "reasoning_content") or get_value(delta, "reasoning")
            if reasoning_delta:
                events.append(
                    StreamEvent(
                        type="reasoning_delta",
                        delta=reasoning_delta,
                        raw_metadata=object_to_dict(chunk),
                    )
                )

            for tool_call in get_value(delta, "tool_calls", []) or []:
                function = get_value(tool_call, "function", {}) or {}
                events.append(
                    StreamEvent(
                        type="tool_call_delta",
                        tool_call=make_tool_call(
                            id=get_value(tool_call, "id"),
                            name=get_value(function, "name"),
                            raw_arguments=get_value(function, "arguments"),
                            metadata=object_to_dict(tool_call),
                        ),
                        raw_metadata=object_to_dict(chunk),
                    )
                )

            finish_reason = normalize_finish_reason(get_value(choice, "finish_reason"))
            if finish_reason != "unknown":
                events.append(
                    StreamEvent(
                        type="message_end",
                        finish_reason=finish_reason,
                        raw_metadata=object_to_dict(chunk),
                    )
                )

        usage = normalize_usage(get_value(chunk, "usage"))
        if usage is not None:
            events.append(
                StreamEvent(type="usage", usage=usage, raw_metadata=object_to_dict(chunk))
            )
        return events
