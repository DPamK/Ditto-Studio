"""Utility helpers shared by provider adapters."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from ditto_studio.provider.errors import ProviderError, classify_provider_error
from ditto_studio.provider.models import ChatMessage, MessagePart, ToolCall, Usage


def object_to_dict(value: Any) -> dict[str, Any]:
    """Best-effort conversion of SDK objects to dictionaries."""

    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "dict"):
        return value.dict()
    if hasattr(value, "__dict__"):
        return dict(value.__dict__)
    return {"value": value}


def get_value(value: Any, key: str, default: Any = None) -> Any:
    """Read an attribute/key from an SDK object or mapping."""

    if isinstance(value, Mapping):
        return value.get(key, default)
    return getattr(value, key, default)


def parse_json_arguments(raw_arguments: str | None) -> dict[str, Any] | None:
    """Parse tool call arguments while preserving invalid raw JSON upstream."""

    if not raw_arguments:
        return {}
    try:
        parsed = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else {"value": parsed}


def make_tool_call(
    *,
    id: str | None,
    name: str | None,
    raw_arguments: str | None,
    metadata: dict[str, Any] | None = None,
) -> ToolCall:
    """Create a normalized tool call with stable fallbacks."""

    safe_id = id or f"tool_call_{abs(hash((name, raw_arguments))) % 10_000_000}"
    return ToolCall(
        id=safe_id,
        name=name or "",
        arguments=parse_json_arguments(raw_arguments),
        raw_arguments=raw_arguments,
        metadata=metadata or {},
    )


def normalize_finish_reason(reason: str | None) -> str:
    """Normalize common finish reasons."""

    if reason in {"stop", "length", "tool_calls", "content_filter"}:
        return reason
    if reason in {"max_tokens", "model_context_window_exceeded"}:
        return "length"
    if reason in {"end_turn"}:
        return "stop"
    return "unknown"


def normalize_usage(
    usage: Any,
    *,
    input_key: str = "prompt_tokens",
    output_key: str = "completion_tokens",
    total_key: str = "total_tokens",
) -> Usage | None:
    """Normalize token usage from SDK objects or mappings."""

    if usage is None:
        return None
    metadata = object_to_dict(usage)
    input_tokens = get_value(usage, input_key)
    output_tokens = get_value(usage, output_key)
    total_tokens = get_value(usage, total_key)
    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens
    return Usage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        metadata=metadata,
    )


def normalize_vendor_error(
    error: Exception,
    *,
    provider: str,
    model: str | None = None,
) -> ProviderError:
    """Convert a vendor exception into a ProviderError."""

    status_code = getattr(error, "status_code", None)
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None) if response is not None else None
    retry_after = None
    if headers is not None:
        raw_retry_after = headers.get("retry-after") or headers.get("Retry-After")
        if raw_retry_after is not None:
            try:
                retry_after = float(raw_retry_after)
            except ValueError:
                retry_after = None

    body = getattr(error, "body", None)
    error_code = getattr(error, "code", None)
    vendor_error_type = getattr(error, "type", None)
    if isinstance(body, Mapping):
        error_code = error_code or body.get("code")
        vendor_error_type = vendor_error_type or body.get("type")

    message = str(error)
    normalized_type, retryable, auth_error, rate_limit, context_length = classify_provider_error(
        status_code=status_code,
        message=message,
        error_type=vendor_error_type,
        error_code=error_code,
    )
    return ProviderError(
        message,
        provider=provider,
        model=model,
        status_code=status_code,
        error_type=normalized_type,
        error_code=error_code,
        retry_after_seconds=retry_after,
        is_retryable=retryable,
        is_auth_error=auth_error,
        is_rate_limit=rate_limit,
        is_context_length_error=context_length,
        raw_error=error,
    )


def openai_message_to_dict(message: ChatMessage) -> dict[str, Any]:
    """Convert a normalized message to OpenAI-compatible chat format."""

    payload: dict[str, Any] = {"role": message.role}
    if message.name:
        payload["name"] = message.name
    if message.tool_call_id:
        payload["tool_call_id"] = message.tool_call_id
    if message.tool_calls:
        payload["tool_calls"] = message.tool_calls

    if isinstance(message.content, list):
        payload["content"] = [openai_part_to_dict(part) for part in message.content]
    else:
        payload["content"] = message.content
    return payload


def openai_part_to_dict(part: MessagePart) -> dict[str, Any]:
    """Convert a typed message part to OpenAI-compatible content part format."""

    if part.type == "text":
        return {"type": "text", "text": part.text or ""}
    if part.type == "image":
        return {"type": "image_url", "image_url": {"url": part.image_url or ""}}
    return {"type": part.type, **part.data}
