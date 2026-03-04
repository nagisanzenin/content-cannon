"""App-wide constants for Content Cannon."""

from pathlib import Path

APP_NAME = "content-cannon"
APP_DISPLAY_NAME = "Content Cannon"
ENV_PREFIX = "CC_"

# Default paths
DEFAULT_CONFIG_DIR = Path.home() / ".content-cannon"
DEFAULT_CONFIG_PATH = DEFAULT_CONFIG_DIR / "config.yaml"
DEFAULT_CREDENTIALS_PATH = DEFAULT_CONFIG_DIR / "credentials.enc"
DEFAULT_MASTER_KEY_PATH = DEFAULT_CONFIG_DIR / "master.key"
DEFAULT_CAMPAIGNS_DIR = DEFAULT_CONFIG_DIR / "campaigns"
DEFAULT_BROWSER_STATE_DIR = DEFAULT_CONFIG_DIR / "browser_state"

# Exit codes
EXIT_SUCCESS = 0
EXIT_PARTIAL_FAILURE = 1
EXIT_FULL_FAILURE = 2
EXIT_CONFIG_ERROR = 3
EXIT_INPUT_ERROR = 4
EXIT_LLM_ERROR = 5

# Platform names
PLATFORM_NAMES = [
    "reddit",
    "devto",
    "twitter",
    "linkedin",
    "hashnode",
    "medium",
    "hn",
    "producthunt",
    "lobsters",
    "indiehackers",
]

API_PLATFORMS = ["reddit", "devto", "twitter", "linkedin", "hashnode", "medium"]
BROWSER_PLATFORMS = ["hn", "producthunt", "lobsters", "indiehackers"]

# Content defaults
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 4096
DEFAULT_LLM_PROVIDER = "claude"
DEFAULT_LLM_MODEL = "claude-sonnet-4-20250514"

# Publishing
MAX_BROWSER_CONCURRENCY = 2
DEFAULT_PUBLISH_DELAY_SECONDS = 0.0

# Culture profiles directory (relative to package)
CULTURE_PROFILES_DIR = "culture_profiles"
TEMPLATES_DIR = "templates"
