"""Tests for AppConfig model."""

import pytest
from pydantic import ValidationError

from content_cannon.models.config import AppConfig, LLMConfig, PublishingConfig


class TestLLMConfig:
    def test_defaults(self) -> None:
        config = LLMConfig()
        assert config.provider == "claude"
        assert config.temperature == 0.7
        assert config.max_tokens == 4096

    def test_invalid_provider(self) -> None:
        with pytest.raises(ValidationError):
            LLMConfig(provider="invalid")

    def test_temperature_bounds(self) -> None:
        with pytest.raises(ValidationError):
            LLMConfig(temperature=-0.1)
        with pytest.raises(ValidationError):
            LLMConfig(temperature=2.1)

    def test_max_tokens_bounds(self) -> None:
        with pytest.raises(ValidationError):
            LLMConfig(max_tokens=100)  # Below 256
        with pytest.raises(ValidationError):
            LLMConfig(max_tokens=50000)  # Above 32768


class TestPublishingConfig:
    def test_defaults(self) -> None:
        config = PublishingConfig()
        assert config.parallel is True
        assert config.max_browser_concurrency == 2
        assert config.confirm_before_publish is True

    def test_browser_concurrency_bounds(self) -> None:
        with pytest.raises(ValidationError):
            PublishingConfig(max_browser_concurrency=0)
        with pytest.raises(ValidationError):
            PublishingConfig(max_browser_concurrency=5)


class TestAppConfig:
    def test_defaults(self) -> None:
        config = AppConfig()
        assert config.llm.provider == "claude"
        assert config.publishing.parallel is True
        assert config.platforms == {}
        assert config.data_dir == "~/.content-cannon"

    def test_full_config(self) -> None:
        config = AppConfig(
            llm=LLMConfig(provider="ollama", model="llama3.1:8b"),
            publishing=PublishingConfig(parallel=False),
            data_dir="/tmp/test-cannon",
        )
        assert config.llm.provider == "ollama"
        assert config.publishing.parallel is False
        assert config.data_dir == "/tmp/test-cannon"
