"""YAML config loader with Pydantic validation."""

import os
from pathlib import Path
from typing import Any

import yaml

from content_cannon.config.paths import get_config_path
from content_cannon.constants import ENV_PREFIX
from content_cannon.exceptions import ConfigError
from content_cannon.models.config import AppConfig, LLMConfig
from content_cannon.models.platform_config import PLATFORM_CONFIG_MAP, PlatformConfig


def load_config(config_path: Path | None = None) -> AppConfig:
    """Load and validate configuration from YAML file.

    Merges with environment variable overrides.

    Args:
        config_path: Path to config file. Uses default if None.

    Returns:
        Validated AppConfig instance.

    Raises:
        ConfigError: If config file is invalid.
    """
    path = config_path or get_config_path()

    if not path.exists():
        # Return default config if no file exists
        return _apply_env_overrides(AppConfig())

    try:
        with open(path, "r") as f:
            raw_data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ConfigError(f"Invalid YAML in {path}: {e}")
    except OSError as e:
        raise ConfigError(f"Cannot read config file {path}: {e}")

    if raw_data is None:
        raw_data = {}

    if not isinstance(raw_data, dict):
        raise ConfigError(f"Config file must be a YAML mapping, got {type(raw_data).__name__}")

    try:
        # Parse platform configs with their specific types
        platforms_raw = raw_data.get("platforms", {})
        parsed_platforms: dict[str, PlatformConfig] = {}

        if isinstance(platforms_raw, dict):
            for platform_name, platform_data in platforms_raw.items():
                if platform_data is None:
                    platform_data = {}
                config_cls = PLATFORM_CONFIG_MAP.get(platform_name, PlatformConfig)
                try:
                    parsed_platforms[platform_name] = config_cls.model_validate(platform_data)
                except Exception as e:
                    raise ConfigError(
                        f"Invalid config for platform '{platform_name}': {e}"
                    )

        raw_data["platforms"] = parsed_platforms

        config = AppConfig.model_validate(raw_data)
    except ConfigError:
        raise
    except Exception as e:
        raise ConfigError(f"Invalid configuration: {e}")

    return _apply_env_overrides(config)


def _apply_env_overrides(config: AppConfig) -> AppConfig:
    """Apply environment variable overrides to config."""
    # LLM provider override
    llm_provider = os.environ.get(f"{ENV_PREFIX}LLM_PROVIDER")
    if llm_provider:
        config.llm.provider = llm_provider

    # LLM model override
    llm_model = os.environ.get(f"{ENV_PREFIX}LLM_MODEL")
    if llm_model:
        config.llm.model = llm_model

    # Ollama host override
    ollama_host = os.environ.get(f"{ENV_PREFIX}OLLAMA_HOST")
    if ollama_host:
        config.llm.ollama_host = ollama_host

    # Data dir override
    data_dir = os.environ.get(f"{ENV_PREFIX}DATA_DIR")
    if data_dir:
        config.data_dir = data_dir

    return config


def save_config(config_yaml: str, config_path: Path | None = None) -> Path:
    """Save configuration YAML to disk.

    Args:
        config_yaml: YAML string to save.
        config_path: Path to save to. Uses default if None.

    Returns:
        Path to the saved config file.
    """
    path = config_path or get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w") as f:
        f.write(config_yaml)

    return path
