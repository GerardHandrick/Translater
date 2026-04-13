"""Factory for creating AI provider instances."""

from __future__ import annotations

from app.ai.base import AIProvider
from app.config import get_settings


def create_provider(provider_name: str, model: str | None = None) -> AIProvider:
    """Create an AI provider instance by name.

    Args:
        provider_name: "claude" or "openai"
        model: Optional model override. Uses provider default if not specified.

    Returns:
        An AIProvider implementation.

    Raises:
        ValueError: If the provider name is not supported.
    """
    settings = get_settings()

    if provider_name == "claude":
        from app.ai.claude_provider import ClaudeProvider

        return ClaudeProvider(
            api_key=settings.claude_api_key,
            model=model or "claude-sonnet-4-20250514",
        )
    elif provider_name == "openai":
        from app.ai.openai_provider import OpenAIProvider

        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=model or "gpt-4o",
        )
    else:
        raise ValueError(f"Unsupported AI provider: {provider_name}")
