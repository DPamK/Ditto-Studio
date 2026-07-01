"""OpenAI provider adapter."""

from __future__ import annotations

from ditto_studio.provider.models import ProviderCapabilities, ProviderProfile
from ditto_studio.provider.openai_compatible import OpenAICompatibleProvider


class OpenAIProvider(OpenAICompatibleProvider):
    """Adapter for the official OpenAI API."""

    def __init__(self, profile: ProviderProfile, **kwargs) -> None:  # type: ignore[no-untyped-def]
        if profile.type != "openai":
            profile = profile.model_copy(update={"type": "openai"})
        super().__init__(profile, **kwargs)

    def validate_config(self) -> None:
        """Validate OpenAI configuration."""

        if not self.profile.api_key:
            from ditto_studio.provider.errors import ProviderError

            raise ProviderError(
                "OpenAI api_key is required.",
                provider=self.profile.name,
                error_type="authentication_error",
                is_auth_error=True,
            )

    def get_capabilities(self) -> ProviderCapabilities:
        """Return OpenAI provider capabilities."""

        return ProviderCapabilities(
            chat=True,
            streaming=True,
            tool_calling=True,
            vision=True,
            structured_output=True,
            json_mode=True,
            embeddings=True,
            audio_input=True,
            audio_output=True,
            reasoning_effort=True,
            parallel_tool_calls=True,
        )
