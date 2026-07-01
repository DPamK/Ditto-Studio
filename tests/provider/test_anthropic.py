"""Tests for the Anthropic adapter."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from ditto_studio.provider import ChatMessage, ChatRequest, ProviderProfile
from ditto_studio.provider.anthropic import AnthropicProvider


class FakeMessages:
    def __init__(self, response: Any) -> None:
        self.response = response
        self.last_payload: dict[str, Any] | None = None

    async def create(self, **payload: Any) -> Any:
        self.last_payload = payload
        return self.response


class FakeAnthropicClient:
    def __init__(self, messages: FakeMessages) -> None:
        self.messages = messages


def test_anthropic_requires_api_key() -> None:
    """Anthropic profiles require credentials."""

    provider = AnthropicProvider(ProviderProfile(name="anthropic", type="anthropic"))

    with pytest.raises(Exception) as caught:
        provider.validate_config()

    assert caught.value.is_auth_error is True


@pytest.mark.asyncio
async def test_anthropic_chat_converts_system_and_tools() -> None:
    """Anthropic requests split system messages and convert OpenAI-style tools."""

    response = SimpleNamespace(
        id="msg_1",
        model="claude-test",
        content=[
            SimpleNamespace(type="text", text="hello"),
            SimpleNamespace(type="tool_use", id="toolu_1", name="lookup", input={"query": "ditto"}),
        ],
        stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=2, output_tokens=4),
    )
    messages = FakeMessages(response=response)
    provider = AnthropicProvider(
        ProviderProfile(name="anthropic", type="anthropic", api_key="test"),
        client=FakeAnthropicClient(messages),  # type: ignore[arg-type]
    )

    result = await provider.chat(
        ChatRequest(
            model="claude-test",
            messages=[
                ChatMessage(role="system", content="be concise"),
                ChatMessage(role="user", content="hello"),
            ],
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "lookup",
                        "description": "Search",
                        "parameters": {"type": "object"},
                    },
                }
            ],
        )
    )

    assert messages.last_payload is not None
    assert messages.last_payload["system"] == "be concise"
    assert messages.last_payload["messages"] == [{"role": "user", "content": "hello"}]
    assert messages.last_payload["tools"][0]["input_schema"] == {"type": "object"}
    assert result.content == "hello"
    assert result.tool_calls[0].name == "lookup"
    assert result.tool_calls[0].arguments == {"query": "ditto"}
    assert result.usage is not None
    assert result.usage.total_tokens == 6
