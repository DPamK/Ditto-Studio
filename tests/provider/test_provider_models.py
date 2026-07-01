"""Tests for provider data models and registry."""

from __future__ import annotations

import pytest

from ditto_studio.provider import ProviderError, ProviderProfile, create_default_registry


def test_default_registry_creates_openai_compatible_provider() -> None:
    """The default registry creates adapters from explicit provider profile types."""

    profile = ProviderProfile(
        name="local-test",
        type="openai_compatible",
        api_key="test",
        base_url="http://localhost:11434/v1",
        is_local=True,
    )

    provider = create_default_registry().create(profile)

    assert provider.profile.name == "local-test"  # type: ignore[attr-defined]


def test_openai_compatible_requires_base_url() -> None:
    """OpenAI-compatible custom providers must be explicit about their endpoint."""

    profile = ProviderProfile(name="custom", type="openai_compatible", api_key="test")

    with pytest.raises(ProviderError) as error:
        create_default_registry().create(profile)

    assert error.value.error_type == "invalid_request_error"


def test_openai_requires_api_key() -> None:
    """Official OpenAI profiles require credentials."""

    profile = ProviderProfile(name="openai-main", type="openai")

    with pytest.raises(ProviderError) as error:
        create_default_registry().create(profile)

    assert error.value.is_auth_error is True
