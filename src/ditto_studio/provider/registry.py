"""Provider adapter registry."""

from __future__ import annotations

from collections.abc import Callable

from ditto_studio.provider.anthropic import AnthropicProvider
from ditto_studio.provider.base import LLMProvider
from ditto_studio.provider.models import ProviderProfile, ProviderType
from ditto_studio.provider.openai import OpenAIProvider
from ditto_studio.provider.openai_compatible import OpenAICompatibleProvider

ProviderFactory = Callable[[ProviderProfile], LLMProvider]


class ProviderRegistry:
    """Registry that creates provider adapters from explicit provider profiles."""

    def __init__(self) -> None:
        self._factories: dict[str, ProviderFactory] = {}

    def register(self, provider_type: ProviderType, factory: ProviderFactory) -> None:
        """Register a provider factory."""

        self._factories[provider_type] = factory

    def create(self, profile: ProviderProfile, *, validate: bool = True) -> LLMProvider:
        """Create a provider adapter for the given profile."""

        try:
            factory = self._factories[profile.type]
        except KeyError as error:
            available = ", ".join(sorted(self._factories))
            message = f"Unsupported provider type '{profile.type}'. Available: {available}"
            raise ValueError(message) from error

        provider = factory(profile)
        if validate:
            provider.validate_config()
        return provider


def create_default_registry() -> ProviderRegistry:
    """Create a registry with built-in provider adapters."""

    registry = ProviderRegistry()
    registry.register("openai", OpenAIProvider)
    registry.register("anthropic", AnthropicProvider)
    registry.register("openai_compatible", OpenAICompatibleProvider)
    return registry
