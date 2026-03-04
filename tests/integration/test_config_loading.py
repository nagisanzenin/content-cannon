"""Integration tests for configuration loading and Pydantic validation.

Validates:
- Default config loads and passes Pydantic validation
- Custom YAML configs parse correctly with platform-specific models
- Environment variable overrides work
- Invalid configs raise appropriate errors
- All 10 platform config types instantiate correctly
"""

import tempfile
from pathlib import Path

import pytest
import yaml

from content_cannon.config.defaults import DEFAULT_CONFIG_YAML, generate_default_config_yaml
from content_cannon.config.loader import load_config, save_config
from content_cannon.exceptions import ConfigError
from content_cannon.models.config import AppConfig, LLMConfig, PublishingConfig
from content_cannon.models.platform_config import (
    PLATFORM_CONFIG_MAP,
    DevtoConfig,
    HackerNewsConfig,
    HashnodeConfig,
    IndieHackersConfig,
    LinkedInConfig,
    LobstersConfig,
    MediumConfig,
    PlatformConfig,
    ProductHuntConfig,
    RedditConfig,
    TwitterConfig,
)


class TestDefaultConfigLoading:
    """Tests that the default config YAML loads and validates."""

    def test_default_config_yaml_is_valid(self):
        """Default YAML string must parse to valid YAML."""
        yaml_str = generate_default_config_yaml()
        data = yaml.safe_load(yaml_str)
        assert isinstance(data, dict)
        assert "llm" in data
        assert "publishing" in data
        assert "platforms" in data

    def test_default_config_produces_valid_appconfig(self, temp_dir: Path):
        """Default config YAML must produce a valid AppConfig model."""
        config_path = temp_dir / "config.yaml"
        config_path.write_text(generate_default_config_yaml())
        config = load_config(config_path)

        assert isinstance(config, AppConfig)
        assert isinstance(config.llm, LLMConfig)
        assert isinstance(config.publishing, PublishingConfig)
        assert config.llm.provider == "claude"
        assert config.llm.model == "claude-sonnet-4-20250514"
        assert config.llm.temperature == 0.7
        assert config.llm.max_tokens == 4096

    def test_default_config_has_all_10_platforms(self, temp_dir: Path):
        """Default config should define all 10 platforms."""
        config_path = temp_dir / "config.yaml"
        config_path.write_text(generate_default_config_yaml())
        config = load_config(config_path)

        expected_platforms = {
            "reddit", "devto", "twitter", "linkedin", "hashnode",
            "medium", "hn", "producthunt", "lobsters", "indiehackers",
        }
        assert set(config.platforms.keys()) == expected_platforms

    def test_default_publishing_config_values(self, temp_dir: Path):
        """Publishing defaults should match BRD requirements."""
        config_path = temp_dir / "config.yaml"
        config_path.write_text(generate_default_config_yaml())
        config = load_config(config_path)

        assert config.publishing.parallel is True
        assert config.publishing.max_browser_concurrency == 2
        assert config.publishing.confirm_before_publish is True
        assert config.publishing.save_campaigns is True

    def test_nonexistent_config_returns_defaults(self, temp_dir: Path):
        """Loading from a nonexistent path returns default AppConfig."""
        config = load_config(temp_dir / "does-not-exist.yaml")
        assert config.llm.provider == "claude"
        assert config.publishing.parallel is True
        assert config.platforms == {}


class TestPlatformConfigTypes:
    """Tests that each platform-specific config type works."""

    def test_reddit_config_type(self, temp_dir: Path):
        """Reddit config should parse with subreddit settings."""
        yaml_content = """
platforms:
  reddit:
    enabled: true
    settings:
      subreddits:
        - programming
        - SideProject
      post_type: text
    delay_seconds: 2.0
"""
        config_path = temp_dir / "config.yaml"
        config_path.write_text(yaml_content)
        config = load_config(config_path)

        reddit = config.platforms.get("reddit")
        assert reddit is not None
        assert isinstance(reddit, RedditConfig)
        assert reddit.enabled is True
        assert reddit.delay_seconds == 2.0

    def test_devto_config_type(self, temp_dir: Path):
        """Dev.to config should parse with tag settings."""
        yaml_content = """
platforms:
  devto:
    enabled: true
    settings:
      tags:
        - python
        - opensource
      published: true
    canonical_url_enabled: true
"""
        config_path = temp_dir / "config.yaml"
        config_path.write_text(yaml_content)
        config = load_config(config_path)

        devto = config.platforms.get("devto")
        assert devto is not None
        assert isinstance(devto, DevtoConfig)

    def test_twitter_config_type(self, temp_dir: Path):
        """Twitter config should parse with thread settings."""
        yaml_content = """
platforms:
  twitter:
    enabled: true
    settings:
      thread: true
      include_hashtags: false
      include_link: true
"""
        config_path = temp_dir / "config.yaml"
        config_path.write_text(yaml_content)
        config = load_config(config_path)

        twitter = config.platforms.get("twitter")
        assert twitter is not None
        assert isinstance(twitter, TwitterConfig)

    def test_all_platform_config_map_entries(self):
        """PLATFORM_CONFIG_MAP should have exactly 10 entries."""
        assert len(PLATFORM_CONFIG_MAP) == 10
        expected = {
            "reddit", "devto", "twitter", "linkedin", "hashnode",
            "medium", "hn", "producthunt", "lobsters", "indiehackers",
        }
        assert set(PLATFORM_CONFIG_MAP.keys()) == expected


class TestEnvOverrides:
    """Tests for environment variable overrides."""

    def test_llm_provider_override(self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch):
        """CC_LLM_PROVIDER should override config file."""
        monkeypatch.setenv("CC_LLM_PROVIDER", "ollama")
        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.llm.provider == "ollama"

    def test_llm_model_override(self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch):
        """CC_LLM_MODEL should override config file."""
        monkeypatch.setenv("CC_LLM_MODEL", "llama3.1:70b")
        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.llm.model == "llama3.1:70b"

    def test_ollama_host_override(self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch):
        """CC_OLLAMA_HOST should override config file."""
        monkeypatch.setenv("CC_OLLAMA_HOST", "http://remote:11434")
        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.llm.ollama_host == "http://remote:11434"

    def test_data_dir_override(self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch):
        """CC_DATA_DIR should override config file."""
        monkeypatch.setenv("CC_DATA_DIR", "/tmp/custom-data")
        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.data_dir == "/tmp/custom-data"


class TestInvalidConfigs:
    """Tests for config error handling."""

    def test_invalid_yaml_syntax(self, temp_dir: Path):
        """Malformed YAML should raise ConfigError."""
        config_path = temp_dir / "config.yaml"
        config_path.write_text("invalid: yaml: content: [")
        with pytest.raises(ConfigError):
            load_config(config_path)

    def test_non_dict_yaml(self, temp_dir: Path):
        """YAML that parses to a non-dict should raise ConfigError."""
        config_path = temp_dir / "config.yaml"
        config_path.write_text("- item1\n- item2\n")
        with pytest.raises(ConfigError, match="YAML mapping"):
            load_config(config_path)

    def test_empty_yaml_returns_defaults(self, temp_dir: Path):
        """Empty YAML file should return default config."""
        config_path = temp_dir / "config.yaml"
        config_path.write_text("")
        config = load_config(config_path)
        assert isinstance(config, AppConfig)

    def test_save_and_reload_roundtrip(self, temp_dir: Path):
        """Config saved and re-loaded should produce equivalent AppConfig."""
        config_path = temp_dir / "config.yaml"
        yaml_content = generate_default_config_yaml()
        save_config(yaml_content, config_path)

        assert config_path.exists()
        config = load_config(config_path)
        assert config.llm.provider == "claude"
        assert len(config.platforms) == 10
