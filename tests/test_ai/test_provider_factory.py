"""Tests for the AI provider factory."""

import pytest

from app.ai.provider_factory import create_provider
from app.ai.claude_provider import ClaudeProvider
from app.ai.openai_provider import OpenAIProvider


class TestCreateProvider:
    def test_creates_claude_provider(self):
        provider = create_provider("claude", "claude-sonnet-4-20250514")
        assert isinstance(provider, ClaudeProvider)

    def test_creates_openai_provider(self):
        provider = create_provider("openai", "gpt-4o")
        assert isinstance(provider, OpenAIProvider)

    def test_raises_for_unknown_provider(self):
        with pytest.raises(ValueError, match="Unsupported AI provider"):
            create_provider("gemini")
