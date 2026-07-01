"""Tests for the OpenAI-compatible adapter."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from ditto_studio.provider import ChatMessage, ChatRequest, ProviderProfile
from ditto_studio.provider.openai_compatible import OpenAICompatibleProvider


class FakeChatCompletions:
    def __init__(
        self,
        response: Any = None,
        stream: Any = None,
        error: Exception | None = None,
    ) -> None:
        self.response = response
        self.stream = stream
        self.error = error
        self.last_payload: dict[str, Any] | None = None

    async def create(self, **payload: Any) -> Any:
        self.last_payload = payload
        if self.error is not None:
            raise self.error
        if payload.get("stream"):
            return self.stream
        return self.response


class FakeOpenAIClient:
    def __init__(self, completions: FakeChatCompletions) -> None:
        self.chat = SimpleNamespace(completions=completions)


class FakeAsyncStream:
    def __init__(self, chunks: list[Any]) -> None:
        self.chunks = chunks

    def __aiter__(self) -> FakeAsyncStream:
        return self

    async def __anext__(self) -> Any:
        if not self.chunks:
            raise StopAsyncIteration
        return self.chunks.pop(0)


def make_provider(completions: FakeChatCompletions) -> OpenAICompatibleProvider:
    """Create an adapter with a fake client."""

    return OpenAICompatibleProvider(
        ProviderProfile(
            name="fake",
            type="openai_compatible",
            api_key="test",
            base_url="http://localhost:1234/v1",
        ),
        client=FakeOpenAIClient(completions),  # type: ignore[arg-type]
    )


@pytest.mark.asyncio
async def test_chat_builds_payload_and_parses_text_usage_and_tool_calls() -> None:
    """The adapter normalizes OpenAI-compatible responses."""

    response = SimpleNamespace(
        id="chatcmpl-test",
        model="fake-model",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="hello",
                    tool_calls=[
                        SimpleNamespace(
                            id="call_1",
                            function=SimpleNamespace(name="lookup", arguments='{"query":"ditto"}'),
                        )
                    ],
                ),
                finish_reason="tool_calls",
            )
        ],
        usage=SimpleNamespace(prompt_tokens=3, completion_tokens=5, total_tokens=8),
    )
    completions = FakeChatCompletions(response=response)
    provider = make_provider(completions)

    result = await provider.chat(
        ChatRequest(
            model="fake-model",
            messages=[ChatMessage(role="user", content="hello")],
            tools=[{"type": "function", "function": {"name": "lookup"}}],
            temperature=0.2,
            max_tokens=100,
        )
    )

    assert completions.last_payload is not None
    assert completions.last_payload["messages"] == [{"role": "user", "content": "hello"}]
    assert completions.last_payload["tools"][0]["function"]["name"] == "lookup"
    assert result.content == "hello"
    assert result.finish_reason == "tool_calls"
    assert result.usage is not None
    assert result.usage.total_tokens == 8
    assert result.tool_calls[0].name == "lookup"
    assert result.tool_calls[0].arguments == {"query": "ditto"}


@pytest.mark.asyncio
async def test_chat_preserves_invalid_tool_arguments() -> None:
    """Invalid JSON tool arguments should not lose the raw value."""

    response = SimpleNamespace(
        id="chatcmpl-test",
        model="fake-model",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=None,
                    tool_calls=[
                        SimpleNamespace(
                            id="call_1",
                            function=SimpleNamespace(name="broken", arguments="{not-json"),
                        )
                    ],
                ),
                finish_reason="tool_calls",
            )
        ],
        usage=None,
    )
    provider = make_provider(FakeChatCompletions(response=response))

    result = await provider.chat(
        ChatRequest(model="fake-model", messages=[ChatMessage(role="user", content="hello")])
    )

    assert result.tool_calls[0].arguments is None
    assert result.tool_calls[0].raw_arguments == "{not-json"


@pytest.mark.asyncio
async def test_chat_stream_normalizes_content_usage_and_end_events() -> None:
    """Streaming chunks are converted to Ditto stream events."""

    chunks = [
        SimpleNamespace(
            choices=[SimpleNamespace(delta=SimpleNamespace(content="he"), finish_reason=None)],
            usage=None,
        ),
        SimpleNamespace(
            choices=[SimpleNamespace(delta=SimpleNamespace(content="llo"), finish_reason="stop")],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
        ),
    ]
    provider = make_provider(FakeChatCompletions(stream=FakeAsyncStream(chunks)))

    events = [
        event
        async for event in provider.chat_stream(
            ChatRequest(model="fake-model", messages=[ChatMessage(role="user", content="hello")])
        )
    ]

    assert [event.type for event in events] == [
        "message_start",
        "content_delta",
        "content_delta",
        "message_end",
        "usage",
    ]
    assert events[1].delta == "he"
    assert events[-2].finish_reason == "stop"
    assert events[-1].usage is not None
    assert events[-1].usage.total_tokens == 2


@pytest.mark.asyncio
async def test_errors_are_normalized_with_retry_flags() -> None:
    """Vendor errors are exposed as ProviderError with structured fields."""

    response = SimpleNamespace(headers={"retry-after": "3"})
    error = RuntimeError("rate limit")
    error.status_code = 429  # type: ignore[attr-defined]
    error.response = response  # type: ignore[attr-defined]
    provider = make_provider(FakeChatCompletions(error=error))

    with pytest.raises(Exception) as caught:
        await provider.chat(
            ChatRequest(model="fake-model", messages=[ChatMessage(role="user", content="hello")])
        )

    normalized = caught.value
    assert normalized.error_type == "rate_limit_error"
    assert normalized.is_retryable is True
    assert normalized.is_rate_limit is True
    assert normalized.retry_after_seconds == 3
