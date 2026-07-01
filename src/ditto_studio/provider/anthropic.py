"""Anthropic provider adapter."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from anthropic import AsyncAnthropic

from ditto_studio.provider.base import LLMProvider
from ditto_studio.provider.errors import ProviderError
from ditto_studio.provider.models import (
    ChatMessage,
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
)


class AnthropicProvider(LLMProvider):
    """Adapter for Anthropic Messages API."""

    def __init__(self, profile: ProviderProfile, *, client: AsyncAnthropic | None = None) -> None:
        self.profile = profile
        self._client = client or AsyncAnthropic(
            api_key=profile.api_key,
            base_url=profile.base_url,
            default_headers=profile.headers or None,
            timeout=profile.timeout,
        )

    def validate_config(self) -> None:
        """Validate Anthropic configuration."""

        if not self.profile.api_key:
            raise ProviderError(
                "Anthropic api_key is required.",
                provider=self.profile.name,
                error_type="authentication_error",
                is_auth_error=True,
            )

    def get_capabilities(self) -> ProviderCapabilities:
        """Return Anthropic provider capabilities."""

        return ProviderCapabilities(
            chat=True,
            streaming=True,
            tool_calling=True,
            vision=True,
            structured_output=False,
            json_mode=False,
            reasoning_effort=True,
        )

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Execute a non-streaming Anthropic message request."""

        try:
            response = await self._client.messages.create(**self._build_message_payload(request))
        except Exception as error:  # noqa: BLE001 - normalize vendor errors.
            raise self.normalize_error_for_model(error, request.model) from error
        return self._parse_message_response(response, request.model)

    async def chat_stream(self, request: ChatRequest) -> AsyncIterator[StreamEvent]:
        """Execute a streaming Anthropic message request."""

        yield StreamEvent(type="message_start", raw_metadata={"model": request.model})
        try:
            async with self._client.messages.stream(
                **self._build_message_payload(request)
            ) as stream:
                async for event in stream:
                    for normalized in self._parse_stream_event(event):
                        yield normalized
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

    def _build_message_payload(self, request: ChatRequest) -> dict[str, Any]:
        system_messages = [m for m in request.messages if m.role == "system"]
        non_system_messages = [m for m in request.messages if m.role != "system"]

        payload: dict[str, Any] = {
            "model": request.model,
            "max_tokens": request.max_tokens or 1024,
            "messages": [
                self._anthropic_message_to_dict(message) for message in non_system_messages
            ],
        }
        if system_messages:
            payload["system"] = "\n\n".join(
                str(message.content or "") for message in system_messages
            )
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.tools is not None:
            payload["tools"] = [self._anthropic_tool_to_dict(tool) for tool in request.tools]
        if request.tool_choice is not None:
            payload["tool_choice"] = self._anthropic_tool_choice(request.tool_choice)
        if request.reasoning is not None and request.reasoning.effort is not None:
            payload["thinking"] = {
                "type": "enabled",
                "budget_tokens": request.reasoning.max_tokens or 1024,
            }
        if self.profile.extra:
            payload.update(self.profile.extra)
        return payload

    def _anthropic_message_to_dict(self, message: ChatMessage) -> dict[str, Any]:
        role = "assistant" if message.role == "assistant" else "user"
        if message.role == "tool":
            return {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": message.tool_call_id or "",
                        "content": str(message.content or ""),
                    }
                ],
            }
        return {"role": role, "content": message.content or ""}

    def _anthropic_tool_to_dict(self, tool: dict[str, Any]) -> dict[str, Any]:
        if tool.get("type") == "function":
            function = tool.get("function", {})
            return {
                "name": function.get("name", ""),
                "description": function.get("description", ""),
                "input_schema": function.get("parameters", {"type": "object"}),
            }
        return tool

    def _anthropic_tool_choice(self, tool_choice: str | dict[str, Any]) -> dict[str, Any] | str:
        if isinstance(tool_choice, str):
            if tool_choice == "auto":
                return {"type": "auto"}
            if tool_choice == "none":
                return {"type": "none"}
            return {"type": "tool", "name": tool_choice}
        return tool_choice

    def _parse_message_response(self, response: Any, requested_model: str) -> ChatResponse:
        content_blocks = get_value(response, "content", []) or []
        text_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_calls = []

        for block in content_blocks:
            block_type = get_value(block, "type")
            if block_type == "text":
                text_parts.append(get_value(block, "text", "") or "")
            elif block_type in {"thinking", "redacted_thinking"}:
                reasoning_parts.append(get_value(block, "thinking", "") or "")
            elif block_type == "tool_use":
                raw_arguments = get_value(block, "input")
                tool_calls.append(
                    make_tool_call(
                        id=get_value(block, "id"),
                        name=get_value(block, "name"),
                        raw_arguments=None if isinstance(raw_arguments, str) else None,
                        metadata={"input": raw_arguments, **object_to_dict(block)},
                    ).model_copy(
                        update={
                            "arguments": raw_arguments if isinstance(raw_arguments, dict) else None,
                            "raw_arguments": (
                                raw_arguments if isinstance(raw_arguments, str) else None
                            ),
                        }
                    )
                )

        usage = normalize_usage(
            get_value(response, "usage"),
            input_key="input_tokens",
            output_key="output_tokens",
            total_key="total_tokens",
        )
        return ChatResponse(
            id=get_value(response, "id"),
            model=get_value(response, "model", requested_model) or requested_model,
            content="".join(text_parts) or None,
            tool_calls=tool_calls,
            finish_reason=normalize_finish_reason(get_value(response, "stop_reason")),
            usage=usage,
            reasoning_content="".join(reasoning_parts) or None,
            raw_metadata=object_to_dict(response),
        )

    def _parse_stream_event(self, event: Any) -> list[StreamEvent]:
        event_type = get_value(event, "type")
        raw = object_to_dict(event)
        if event_type == "content_block_delta":
            delta = get_value(event, "delta", {}) or {}
            delta_type = get_value(delta, "type")
            if delta_type == "text_delta":
                return [
                    StreamEvent(
                        type="content_delta",
                        delta=get_value(delta, "text"),
                        raw_metadata=raw,
                    )
                ]
            if delta_type == "thinking_delta":
                return [
                    StreamEvent(
                        type="reasoning_delta",
                        delta=get_value(delta, "thinking"),
                        raw_metadata=raw,
                    )
                ]
        if event_type == "message_delta":
            usage = normalize_usage(
                get_value(event, "usage"),
                input_key="input_tokens",
                output_key="output_tokens",
                total_key="total_tokens",
            )
            stop_reason = normalize_finish_reason(
                get_value(get_value(event, "delta", {}), "stop_reason")
            )
            events: list[StreamEvent] = []
            if usage is not None:
                events.append(StreamEvent(type="usage", usage=usage, raw_metadata=raw))
            if stop_reason != "unknown":
                events.append(
                    StreamEvent(
                        type="message_end",
                        finish_reason=stop_reason,
                        raw_metadata=raw,
                    )
                )
            return events
        if event_type == "message_stop":
            return [StreamEvent(type="message_end", raw_metadata=raw)]
        return []
