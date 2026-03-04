"""Path resolution utilities for Content Cannon."""

import os
from pathlib import Path

from content_cannon.constants import (
    DEFAULT_CAMPAIGNS_DIR,
    DEFAULT_CONFIG_DIR,
    DEFAULT_CONFIG_PATH,
    DEFAULT_CREDENTIALS_PATH,
    DEFAULT_MASTER_KEY_PATH,
    DEFAULT_BROWSER_STATE_DIR,
    ENV_PREFIX,
)


def get_data_dir() -> Path:
    """Get the data directory, respecting CC_DATA_DIR env var."""
    env_dir = os.environ.get(f"{ENV_PREFIX}DATA_DIR")
    if env_dir:
        return Path(env_dir).expanduser()
    return DEFAULT_CONFIG_DIR


def get_config_path() -> Path:
    """Get the config file path, respecting CC_CONFIG_PATH env var."""
    env_path = os.environ.get(f"{ENV_PREFIX}CONFIG_PATH")
    if env_path:
        return Path(env_path).expanduser()
    return get_data_dir() / "config.yaml"


def get_config_dir() -> Path:
    """Get the configuration directory."""
    return get_data_dir()


def get_campaigns_dir() -> Path:
    """Get the campaigns storage directory."""
    return get_data_dir() / "campaigns"


def get_credentials_path() -> Path:
    """Get the encrypted credentials file path."""
    return get_data_dir() / "credentials.enc"


def get_master_key_path() -> Path:
    """Get the master encryption key file path."""
    return get_data_dir() / "master.key"


def get_browser_state_dir() -> Path:
    """Get the browser state directory for Playwright sessions."""
    return get_data_dir() / "browser_state"


def get_culture_profiles_dir() -> Path:
    """Get the culture profiles directory.

    First checks for user-customized profiles in the data dir,
    then falls back to bundled profiles.
    """
    user_dir = get_data_dir() / "culture_profiles"
    if user_dir.exists():
        return user_dir

    # Fall back to bundled profiles (relative to package)
    package_dir = Path(__file__).parent.parent.parent.parent
    bundled_dir = package_dir / "culture_profiles"
    if bundled_dir.exists():
        return bundled_dir

    return user_dir


def get_templates_dir() -> Path:
    """Get the content templates directory."""
    user_dir = get_data_dir() / "templates"
    if user_dir.exists():
        return user_dir

    package_dir = Path(__file__).parent.parent.parent.parent
    bundled_dir = package_dir / "templates"
    if bundled_dir.exists():
        return bundled_dir

    return user_dir


def ensure_directories() -> None:
    """Create all required directories."""
    dirs = [
        get_data_dir(),
        get_campaigns_dir(),
        get_browser_state_dir(),
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
