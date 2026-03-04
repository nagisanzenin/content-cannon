"""Tests for LLM factory."""

import pytest

from content_cannon.exceptions import LLMError
from content_cannon.llm.claude_provider import ClaudeProvider
from content_cannon.llm.factory import create_provider
from content_cannon.llm.ollama_provider import OllamaProvider
from content_cannon.models.config import LLMConfig


class TestLLMFactory:
    def test_create_claude_provider(self) -> None:
        config = LLMConfig(provider="claude", model="claude-sonnet-4-20250514")
        provider = create_provider(config)
        assert isinstance(provider, ClaudeProvider)
        assert provider.get_model_name() == "claude-sonnet-4-20250514"

    def test_create_ollama_provider(self) -> None:
        config = LLMConfig(
            provider="ollama",
            model="llama3.1:8b",
            ollama_host="http://localhost:11434",
        )
        provider = create_provider(config)
        assert isinstance(provider, OllamaProvider)
        assert provider.get_model_name() == "llama3.1:8b"

    def test_unknown_provider_raises(self) -> None:
        config = LLMConfig.model_construct(
            provider="unknown",
            model="test",
            temperature=0.7,
            max_tokens=4096,
            ollama_host="http://localhost:11434",
        )

        with pytest.raises(LLMError, match="Unknown LLM provider"):
            create_provider(config)
