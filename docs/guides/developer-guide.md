# Content Cannon -- Developer Guide

This guide covers the project structure, development setup, architecture internals, and how to extend Content Cannon with new platform adapters or LLM providers.

## Project Structure

```
services/content-cannon/
├── pyproject.toml                    # Package metadata, dependencies, tool config
├── README.md                         # User-facing documentation
├── src/content_cannon/
│   ├── __init__.py                   # Package version (__version__ = "0.1.0")
│   ├── constants.py                  # App-wide constants, platform names, exit codes
│   ├── exceptions.py                 # Custom exception hierarchy
│   │
│   ├── cli/                          # Click CLI commands
│   │   ├── main.py                   # Root CLI group, global options, entry point
│   │   ├── fire.py                   # `fire` command -- generate and publish
│   │   ├── preview.py                # `preview` command -- generate and display
│   │   ├── auth.py                   # `auth` command group -- add, verify, list
│   │   ├── campaign.py               # `campaign` command group -- list, retry
│   │   ├── config_cmd.py             # `config` command group -- init, show
│   │   ├── platforms.py              # `platforms` command group -- list, test
│   │   └── formatters.py             # Rich output formatting utilities
│   │
│   ├── core/                         # Business logic layer
│   │   ├── engine.py                 # ContentEngine -- main orchestrator
│   │   ├── topic_parser.py           # URL/file/text -> TopicKnowledge via LLM
│   │   ├── content_generator.py      # TopicKnowledge -> GeneratedContent per platform
│   │   ├── publisher.py              # Parallel publishing with asyncio.gather
│   │   └── hooks.py                  # Pre-publish and post-publish hook system
│   │
│   ├── adapters/                     # Platform adapter layer
│   │   ├── base.py                   # BaseAdapter, APIAdapter, BrowserAdapter ABCs
│   │   ├── registry.py               # AdapterRegistry -- discovery and lookup
│   │   ├── api/                      # API-based adapters
│   │   │   ├── reddit.py             # Reddit (PRAW)
│   │   │   ├── devto.py              # Dev.to (REST)
│   │   │   ├── twitter.py            # Twitter/X (REST v2)
│   │   │   ├── linkedin.py           # LinkedIn (REST)
│   │   │   ├── hashnode.py           # Hashnode (GraphQL via gql)
│   │   │   └── medium.py             # Medium (REST)
│   │   └── browser/                  # Browser automation adapters (Playwright)
│   │       ├── hackernews.py         # Hacker News
│   │       ├── producthunt.py        # Product Hunt
│   │       ├── lobsters.py           # Lobsters
│   │       └── indiehackers.py       # IndieHackers
│   │
│   ├── llm/                          # LLM provider abstraction
│   │   ├── base.py                   # LLMProvider ABC
│   │   ├── factory.py                # create_provider() factory function
│   │   ├── claude_provider.py        # Claude via Anthropic SDK
│   │   ├── ollama_provider.py        # Ollama for local inference
│   │   └── prompts.py                # System and user prompt builders
│   │
│   ├── auth/                         # Credential management
│   │   ├── store.py                  # EncryptedCredentialStore (Fernet)
│   │   ├── resolver.py               # CredentialResolver (env vars > store)
│   │   ├── fields.py                 # Per-platform credential field definitions
│   │   └── wizard.py                 # Interactive CLI auth wizard
│   │
│   ├── config/                       # Configuration system
│   │   ├── loader.py                 # YAML config loader with Pydantic validation
│   │   ├── paths.py                  # Path resolution utilities
│   │   └── defaults.py               # Default config.yaml generator
│   │
│   ├── campaigns/                    # Campaign persistence
│   │   └── manager.py                # CampaignManager -- save/load/list/update
│   │
│   ├── models/                       # Pydantic data models
│   │   ├── config.py                 # AppConfig, LLMConfig, PublishingConfig
│   │   ├── platform_config.py        # PlatformConfig + per-platform subclasses
│   │   ├── content.py                # GeneratedContent, ThreadTweet
│   │   ├── publish.py                # PublishResult
│   │   ├── campaign.py               # Campaign, CampaignStatus
│   │   ├── topic.py                  # TopicKnowledge, TopicInputType
│   │   ├── credentials.py            # Credential models (RedditCredentials, etc.)
│   │   └── culture.py                # CultureProfile, CultureExample, AntiPattern
│   │
│   └── plugins/                      # Plugin system (entry point discovery)
│       └── __init__.py
│
├── culture_profiles/                 # Platform culture profiles (YAML)
│   ├── reddit.yaml
│   ├── devto.yaml
│   ├── twitter.yaml
│   ├── linkedin.yaml
│   ├── hashnode.yaml
│   ├── medium.yaml
│   ├── hackernews.yaml
│   ├── producthunt.yaml
│   ├── lobsters.yaml
│   └── indiehackers.yaml
│
├── templates/                        # Content generation templates
│
└── tests/
    ├── conftest.py                   # Shared fixtures
    ├── unit/                         # Unit tests
    │   ├── test_adapter_base.py
    │   ├── test_adapter_registry.py
    │   ├── test_auth_fields.py
    │   ├── test_campaign_manager.py
    │   ├── test_config_loader.py
    │   ├── test_credential_resolver.py
    │   ├── test_credential_store.py
    │   ├── test_engine.py
    │   ├── test_exceptions.py
    │   ├── test_formatters.py
    │   ├── test_hooks.py
    │   ├── test_publisher.py
    │   └── test_topic_parser.py
    ├── integration/                  # Integration tests
    └── cli/                          # CLI tests (Click CliRunner)
```

## Setting Up the Dev Environment

### Prerequisites

- Python 3.11 or later
- pip (or pipx for isolated installs)
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/user/content-cannon.git
cd content-cannon/services/content-cannon

# Install in editable mode with dev dependencies
pip install -e ".[dev]"

# Install Playwright browsers for browser adapter tests
playwright install chromium
```

### Verify the installation

```bash
# Check the CLI is available
content-cannon --version

# Run the test suite
pytest

# Run linting
ruff check src/ tests/

# Run type checking
mypy src/
```

## Running Tests

Content Cannon uses pytest with pytest-asyncio for async tests.

### Run all tests

```bash
pytest
```

### Run with coverage

```bash
pytest --cov=content_cannon --cov-report=term-missing
```

### Run specific test files

```bash
# Unit tests only
pytest tests/unit/

# A specific test file
pytest tests/unit/test_adapter_registry.py

# A specific test function
pytest tests/unit/test_engine.py::test_get_enabled_platforms
```

### Run with verbose output

```bash
pytest -v
```

### Test configuration

Test settings are in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

The `asyncio_mode = "auto"` setting means all `async def test_*` functions are automatically run as asyncio coroutines without needing `@pytest.mark.asyncio`.

### Mocking in tests

- **HTTP requests**: Use `respx` to mock httpx async clients
- **PRAW (Reddit)**: Use `pytest-mock` to patch PRAW's synchronous methods
- **Playwright**: Use `pytest-playwright` fixtures or mock the browser context
- **LLM providers**: Mock the `LLMProvider.generate()` method to return predetermined responses
- **Credential store**: Use temporary directories with `tmp_path` fixture

## Architecture

### Core flow

The `fire` command executes this pipeline:

1. **Topic Parsing** (`TopicParser`): Detect input type (URL, file, text), fetch/read content, call LLM to extract `TopicKnowledge` (name, facts, features, value propositions, audience, tech stack)
2. **Content Generation** (`ContentGenerator`): For each enabled platform, load the culture profile, build a system prompt incorporating culture rules, and call the LLM to generate platform-specific `GeneratedContent`
3. **Publishing** (`Publisher`): Authenticate all adapters, run `asyncio.gather()` across all adapter `publish()` calls, collect `PublishResult` objects. Browser adapters are throttled by a semaphore (default: 2 concurrent)
4. **Campaign Saving** (`CampaignManager`): Save the complete campaign (topic, content, results, timestamps) as JSON to `~/.content-cannon/campaigns/`

### Adapter system

All platform adapters implement `BaseAdapter`:

```python
class BaseAdapter(ABC):
    platform_name: str = ""
    platform_type: str = ""  # "api" or "browser"
    display_name: str = ""

    @abstractmethod
    async def authenticate(self, credentials: dict[str, Any]) -> None: ...

    @abstractmethod
    async def validate_credentials(self) -> bool: ...

    @abstractmethod
    async def publish(self, content: GeneratedContent) -> PublishResult: ...

    @abstractmethod
    def preview(self, content: GeneratedContent) -> str: ...
```

Two base classes provide shared infrastructure:

- **`APIAdapter`**: Adds `_sanitize_error()` for redacting credentials from error messages, and `close()` for httpx client cleanup.
- **`BrowserAdapter`**: Adds `_get_context()` for Playwright browser context with encrypted state persistence, `_save_encrypted_state()` for session encryption, and `_cleanup()` for browser resource release.

### Adapter discovery

The `AdapterRegistry` discovers adapters through two mechanisms:

1. **Directory scanning**: All modules in `adapters/api/` and `adapters/browser/` are imported. Each module must export a class named `Adapter` with a non-empty `platform_name` attribute.
2. **Entry points**: External packages register adapters via the `content_cannon.adapters` entry point group. These are loaded after built-in adapters.

### LLM provider system

The `LLMProvider` ABC defines the interface:

```python
class LLMProvider(ABC):
    provider_name: str

    @abstractmethod
    async def generate(
        self, system_prompt: str, user_prompt: str,
        max_tokens: int = 4096, temperature: float = 0.7,
    ) -> str: ...

    @abstractmethod
    async def is_available(self) -> bool: ...

    @abstractmethod
    def get_model_name(self) -> str: ...
```

The factory function `create_provider(config: LLMConfig)` instantiates the correct provider based on configuration.

### Auth system

Credential resolution follows a priority chain:

1. **Environment variables**: `CC_{PLATFORM}_{FIELD}` (e.g., `CC_REDDIT_CLIENT_ID`)
2. **Encrypted store**: `~/.content-cannon/credentials.enc` decrypted with `~/.content-cannon/master.key`

The `CredentialResolver` checks environment variables first. If all required fields for a platform are present as env vars, those are used. Otherwise, it falls back to the encrypted store.

### Hook system

The `HookRunner` supports pre-publish and post-publish hooks:

- **Pre-hooks**: `async (platform_name, GeneratedContent) -> Optional[GeneratedContent]`. Can modify content before publishing. Returning `None` means no modification.
- **Post-hooks**: `async (platform_name, PublishResult) -> None`. For logging, notifications, or analytics. Run in parallel via `asyncio.gather()`.

Hooks are registered programmatically. They do not block publishing on failure.

## Adding a New Platform Adapter

This section walks through adding a new platform adapter, using a hypothetical "Mastodon" adapter as an example.

### Step 1: Choose the base class

- Use `APIAdapter` if the platform has a write API
- Use `BrowserAdapter` if the platform requires browser automation

### Step 2: Create the adapter module

Create a new file in the appropriate directory:

```python
# src/content_cannon/adapters/api/mastodon.py

from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class Adapter(APIAdapter):
    """Mastodon adapter using the Mastodon REST API."""

    platform_name = "mastodon"
    display_name = "Mastodon"

    def __init__(self) -> None:
        self._access_token: Optional[str] = None
        self._instance_url: Optional[str] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Set up authentication with Mastodon instance."""
        self._access_token = credentials["access_token"]
        self._instance_url = credentials.get("instance_url", "https://mastodon.social")
        self._client = httpx.AsyncClient(
            base_url=self._instance_url,
            headers={"Authorization": f"Bearer {self._access_token}"},
            timeout=30.0,
        )

    async def validate_credentials(self) -> bool:
        """Verify credentials by calling the verify_credentials endpoint."""
        if not self._client:
            return False
        try:
            response = await self._client.get("/api/v1/accounts/verify_credentials")
            return response.status_code == 200
        except Exception:
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish a toot to Mastodon."""
        if not self._client:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated.",
                error_code="AUTH_FAILED",
            )

        try:
            response = await self._client.post(
                "/api/v1/statuses",
                json={"status": content.body[:500]},
            )
            response.raise_for_status()
            data = response.json()

            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url=data.get("url"),
                platform_post_id=data.get("id"),
                published_at=datetime.now(timezone.utc),
            )
        except Exception as e:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message=self._sanitize_error(str(e)),
                error_code="PUBLISH_FAILED",
                retryable=True,
            )

    def preview(self, content: GeneratedContent) -> str:
        """Return a Rich-formatted preview."""
        lines = [
            f"[bold]Toot:[/bold]",
            "",
            content.body[:500],
        ]
        if content.tags:
            lines.append(f"\n[dim]Tags: {', '.join(content.tags)}[/dim]")
        return "\n".join(lines)
```

Key requirements:
- The class must be named `Adapter`
- It must set `platform_name` to a non-empty string
- It must implement all four abstract methods

### Step 3: Add credential field definitions

Add the platform's credential fields to `src/content_cannon/auth/fields.py`:

```python
"mastodon": PlatformCredentialInfo(
    platform_name="mastodon",
    display_name="Mastodon",
    fields=[
        CredentialFieldInfo("access_token", "Access Token"),
        CredentialFieldInfo("instance_url", "Instance URL", secret=False, required=False),
    ],
    docs_url="https://mastodon.social/settings/applications",
    auth_type="token",
),
```

### Step 4: Add credential model

Add a credential model to `src/content_cannon/models/credentials.py`:

```python
class MastodonCredentials(BaseModel):
    access_token: SecretStr
    instance_url: str = "https://mastodon.social"
```

Register it in the `CredentialStore` model and in `auth/resolver.py`'s `CREDENTIAL_MODEL_MAP`.

### Step 5: Add platform config (optional)

If the platform needs specific settings, add a config class in `src/content_cannon/models/platform_config.py`:

```python
class MastodonConfig(PlatformConfig):
    class MastodonSettings(BaseModel):
        max_chars: int = Field(default=500, description="Maximum toot length")
        visibility: str = Field(default="public", description="Toot visibility")

    settings: MastodonSettings = Field(default_factory=MastodonSettings)
```

Register it in `PLATFORM_CONFIG_MAP`.

### Step 6: Add a culture profile

Create `culture_profiles/mastodon.yaml`:

```yaml
platform_name: mastodon
display_name: Mastodon
audience_description: "Mastodon is a decentralized social network popular with..."
audience_expertise: mixed
tone: casual
voice_guidelines:
  - "Be conversational and genuine"
  - "Avoid corporate-speak"
format_type: plain_text
title_guidelines:
  - "No titles -- Mastodon uses free-form toots"
body_guidelines:
  - "Keep under 500 characters"
  - "Use content warnings (CW) for sensitive topics"
max_length: 500
good_examples:
  - title: ""
    excerpt: "Just released v2.0 of my RSS reader..."
    why_it_works: "Personal, concise, no hard sell"
anti_patterns:
  - pattern: "Thread spam"
    example: "1/47 Let me tell you about..."
    consequence: "Users mute or block"
self_promotion_rules:
  - "Share genuinely useful things, not every update"
```

### Step 7: Add the platform name to constants

Add `"mastodon"` to the `PLATFORM_NAMES` list and the appropriate category list in `src/content_cannon/constants.py`.

### Step 8: Write tests

Create `tests/unit/test_mastodon_adapter.py`:

```python
import pytest
from content_cannon.adapters.api.mastodon import Adapter
from content_cannon.models.content import GeneratedContent


@pytest.fixture
def adapter():
    return Adapter()


def test_platform_name(adapter):
    assert adapter.platform_name == "mastodon"
    assert adapter.platform_type == "api"


def test_preview(adapter):
    content = GeneratedContent(
        platform_name="mastodon",
        body="Hello world!",
        llm_provider="claude",
        llm_model="test",
    )
    result = adapter.preview(content)
    assert "Hello world!" in result
```

## Adding a New LLM Provider

### Step 1: Implement the LLMProvider interface

Create a new file in `src/content_cannon/llm/`:

```python
# src/content_cannon/llm/openai_provider.py

from content_cannon.llm.base import LLMProvider
from content_cannon.exceptions import LLMError


class OpenAIProvider(LLMProvider):
    provider_name = "openai"

    def __init__(self, model: str = "gpt-4", api_key: str | None = None) -> None:
        self.model = model
        self.api_key = api_key or os.environ.get("CC_OPENAI_API_KEY")

    async def generate(
        self, system_prompt: str, user_prompt: str,
        max_tokens: int = 4096, temperature: float = 0.7,
    ) -> str:
        # Implement generation using the OpenAI SDK
        ...

    async def is_available(self) -> bool:
        # Check if the API is reachable
        ...

    def get_model_name(self) -> str:
        return self.model
```

### Step 2: Register in the factory

Update `src/content_cannon/llm/factory.py`:

```python
elif config.provider == "openai":
    return OpenAIProvider(model=config.model)
```

### Step 3: Update the LLMConfig model

In `src/content_cannon/models/config.py`, update the `provider` field pattern to include the new provider:

```python
provider: str = Field(
    default="claude",
    pattern="^(claude|ollama|openai)$",
    description="LLM provider: 'claude', 'ollama', or 'openai'",
)
```

## Code Style and Conventions

Content Cannon uses the following tools and conventions:

### Linting and formatting

- **Ruff** is used for both linting and formatting (replaces flake8, isort, and black)
- Line length: 100 characters
- Target Python version: 3.11
- Enabled lint rules: `E`, `F`, `I`, `N`, `W`, `UP`, `B`, `A`, `C4`, `SIM`, `TCH`

```bash
# Check for lint errors
ruff check src/ tests/

# Auto-fix lint errors
ruff check src/ tests/ --fix

# Format code
ruff format src/ tests/
```

### Type checking

- **mypy** with strict mode enabled
- Pydantic mypy plugin is configured for model validation

```bash
mypy src/
```

### Conventions

- All adapter modules export a class named `Adapter` (not the platform-specific name). The `platform_name` attribute identifies the platform.
- All CLI commands are async internally, bridged from Click's synchronous handlers via `asyncio.run()`.
- Credentials are never logged, printed, or stored in campaign JSON files. The `BaseAdapter._sanitize_error()` method redacts sensitive data from error messages.
- Pydantic `SecretStr` is used for all credential fields to prevent accidental exposure via `repr()` or `str()`.
- All file writes for sensitive data (master key, credentials) use `os.open()` with explicit `0o600` permissions to prevent race conditions with default `umask`.

### Naming conventions

- Modules: `snake_case.py`
- Classes: `PascalCase`
- Functions and methods: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- Private methods: `_leading_underscore`
- Test files: `test_<module_name>.py`
- Test functions: `test_<description>`

## PR Guidelines

When submitting a pull request:

1. **Branch naming**: Use `feature/<name>`, `fix/<name>`, or `chore/<name>`.
2. **Tests**: Add or update tests for any code changes. Run `pytest` and ensure all tests pass.
3. **Linting**: Run `ruff check src/ tests/` with no errors.
4. **Type checking**: Run `mypy src/` with no errors.
5. **Commit messages**: Use clear, descriptive messages. Prefix with the area: `adapters: add Mastodon adapter`, `cli: fix --dry-run campaign save`, `auth: handle expired tokens`.
6. **One concern per PR**: Keep pull requests focused on a single feature or fix.
7. **Documentation**: Update the README and relevant docs if adding user-facing features.
8. **No secrets**: Never commit credentials, API keys, or `.env` files.
