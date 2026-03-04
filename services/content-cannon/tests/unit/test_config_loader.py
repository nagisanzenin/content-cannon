"""Tests for config loading and validation."""

import pytest
from pathlib import Path

from content_cannon.config.defaults import generate_default_config_yaml
from content_cannon.config.loader import load_config, save_config
from content_cannon.exceptions import ConfigError
from content_cannon.models.config import AppConfig


class TestConfigLoader:
    def test_load_default_config(self, temp_dir: Path) -> None:
        """Loading from nonexistent path should return defaults."""
        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.llm.provider == "claude"
        assert config.publishing.parallel is True

    def test_load_valid_config(self, temp_dir: Path) -> None:
        config_path = temp_dir / "config.yaml"
        config_yaml = generate_default_config_yaml()
        config_path.write_text(config_yaml)

        config = load_config(config_path)
        assert config.llm.provider == "claude"
        assert config.platforms.get("reddit") is not None

    def test_load_invalid_yaml(self, temp_dir: Path) -> None:
        config_path = temp_dir / "config.yaml"
        config_path.write_text("invalid: yaml: content: [")

        with pytest.raises(ConfigError):
            load_config(config_path)

    def test_save_config(self, temp_dir: Path) -> None:
        config_path = temp_dir / "config.yaml"
        yaml_content = generate_default_config_yaml()
        result_path = save_config(yaml_content, config_path)

        assert result_path.exists()
        assert result_path.read_text() == yaml_content

    def test_env_override_provider(self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CC_LLM_PROVIDER", "ollama")

        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.llm.provider == "ollama"

    def test_env_override_model(self, temp_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CC_LLM_MODEL", "llama3.1:70b")

        config = load_config(temp_dir / "nonexistent.yaml")
        assert config.llm.model == "llama3.1:70b"


class TestDefaultConfig:
    def test_default_config_is_valid_yaml(self) -> None:
        import yaml
        yaml_str = generate_default_config_yaml()
        data = yaml.safe_load(yaml_str)
        assert isinstance(data, dict)
        assert "llm" in data
        assert "platforms" in data

    def test_default_config_parses_to_app_config(self, temp_dir: Path) -> None:
        config_path = temp_dir / "config.yaml"
        config_path.write_text(generate_default_config_yaml())
        config = load_config(config_path)
        assert isinstance(config, AppConfig)
