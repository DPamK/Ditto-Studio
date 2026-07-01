"""Optional real-provider smoke tests.

These tests are intentionally skipped by default because they call external
provider APIs and may consume quota. To run them locally, configure `.env` with
CHAT_TEST_KEY, CHAT_TEST_MODEL, CHAT_TEST_OPENAI_URL and/or
CHAT_TEST_ANTHROPIC_URL, then set:

    DITTO_RUN_PROVIDER_SMOKE=1
"""

from __future__ import annotations

import os

import pytest
from dotenv import load_dotenv

from ditto_studio.provider import ChatMessage, ChatRequest, ProviderProfile
from ditto_studio.provider.anthropic import AnthropicProvider
from ditto_studio.provider.openai import OpenAIProvider
from ditto_studio.provider.openai_compatible import OpenAICompatibleProvider


def _skip_unless_smoke_enabled() -> None:
    if os.getenv("DITTO_RUN_PROVIDER_SMOKE") != "1":
        pytest.skip("Set DITTO_RUN_PROVIDER_SMOKE=1 to call a real provider API.")


def _load_openai_smoke_config() -> tuple[str, str, str]:
    load_dotenv(".env")
    api_key = os.getenv("CHAT_TEST_KEY")
    model = os.getenv("CHAT_TEST_MODEL")
    base_url = os.getenv("CHAT_TEST_OPENAI_URL")
    if not api_key or not model or not base_url:
        pytest.skip(
            "Set CHAT_TEST_KEY, CHAT_TEST_MODEL, and CHAT_TEST_OPENAI_URL in .env "
            "to run provider smoke tests."
        )
    return api_key, model, base_url


def _load_anthropic_smoke_config() -> tuple[str, str, str]:
    load_dotenv(".env")
    api_key = os.getenv("CHAT_TEST_KEY")
    model = os.getenv("CHAT_TEST_MODEL")
    base_url = os.getenv("CHAT_TEST_ANTHROPIC_URL")
    if not api_key or not model or not base_url:
        pytest.skip(
            "Set CHAT_TEST_KEY, CHAT_TEST_MODEL, and CHAT_TEST_ANTHROPIC_URL in .env "
            "to run Anthropic provider smoke tests."
        )
    return api_key, model, base_url


def _assert_smoke_response(
    response_model: str,
    content: str | None,
    usage_total: int | None,
) -> None:
    assert response_model
    assert content is None or isinstance(content, str)
    if usage_total is not None:
        assert usage_total > 0


@pytest.mark.asyncio
@pytest.mark.integration
async def test_openai_compatible_real_chat_smoke() -> None:
    """Verify an OpenAI-compatible provider can complete a real chat request."""

    _skip_unless_smoke_enabled()
    api_key, model, base_url = _load_openai_smoke_config()
    provider = OpenAICompatibleProvider(
        ProviderProfile(
            name="chat-test",
            type="openai_compatible",
            api_key=api_key,
            base_url=base_url,
        )
    )

    response = await provider.chat(
        ChatRequest(
            model=model,
            messages=[ChatMessage(role="user", content="Say OK in one word.")],
            max_tokens=128,
            temperature=0,
        )
    )

    _assert_smoke_response(
        response_model=response.model,
        content=response.content,
        usage_total=response.usage.total_tokens if response.usage else None,
    )
    assert response.finish_reason in {"stop", "length", "unknown"}
    assert response.content or response.reasoning_content or response.tool_calls


@pytest.mark.asyncio
@pytest.mark.integration
async def test_openai_provider_real_chat_smoke() -> None:
    """Verify the OpenAI adapter can complete a real chat request."""

    _skip_unless_smoke_enabled()
    api_key, model, base_url = _load_openai_smoke_config()
    provider = OpenAIProvider(
        ProviderProfile(
            name="chat-test-openai",
            type="openai",
            api_key=api_key,
            base_url=base_url,
        )
    )

    response = await provider.chat(
        ChatRequest(
            model=model,
            messages=[ChatMessage(role="user", content="Say OK in one word.")],
            max_tokens=128,
            temperature=0,
        )
    )

    _assert_smoke_response(
        response_model=response.model,
        content=response.content,
        usage_total=response.usage.total_tokens if response.usage else None,
    )
    assert response.finish_reason in {"stop", "length", "unknown"}
    assert response.content or response.reasoning_content or response.tool_calls


@pytest.mark.asyncio
@pytest.mark.integration
async def test_anthropic_provider_real_chat_smoke() -> None:
    """Verify the Anthropic adapter can complete a real chat request."""

    _skip_unless_smoke_enabled()
    api_key, model, base_url = _load_anthropic_smoke_config()
    provider = AnthropicProvider(
        ProviderProfile(
            name="chat-test-anthropic",
            type="anthropic",
            api_key=api_key,
            base_url=base_url,
        )
    )

    response = await provider.chat(
        ChatRequest(
            model=model,
            messages=[ChatMessage(role="user", content="Say OK in one word.")],
            max_tokens=128,
            temperature=0,
        )
    )

    _assert_smoke_response(
        response_model=response.model,
        content=response.content,
        usage_total=response.usage.total_tokens if response.usage else None,
    )
    assert response.finish_reason in {"stop", "length", "unknown"}
    assert response.content or response.reasoning_content or response.tool_calls
