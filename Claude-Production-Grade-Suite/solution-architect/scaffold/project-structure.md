# Project Structure — Content Cannon

## Complete File Tree

```
content-cannon/
│
├── pyproject.toml                          # Project metadata, dependencies, entry points, tool config
├── README.md                               # Project README with installation and usage
├── LICENSE                                 # MIT License
├── CHANGELOG.md                            # Version changelog
├── Makefile                                # Common dev commands (test, lint, format, build)
│
├── src/
│   └── content_cannon/
│       ├── __init__.py                     # Package version (__version__)
│       ├── constants.py                    # App-wide constants (paths, defaults, exit codes)
│       ├── exceptions.py                   # Custom exception hierarchy
│       │
│       ├── cli/                            # CLI Layer (Click commands)
│       │   ├── __init__.py
│       │   ├── main.py                     # Root CLI group, global options, entry point
│       │   ├── fire.py                     # `fire` command — generate + publish
│       │   ├── preview.py                  # `preview` command — generate + display
│       │   ├── auth.py                     # `auth` command group (add, verify, list)
│       │   ├── campaign.py                 # `campaign` command group (list, retry)
│       │   ├── config_cmd.py               # `config` command group (init, show)
│       │   ├── platforms.py                # `platforms` command group (list, test)
│       │   └── formatters.py               # Rich output formatters (tables, panels, progress)
│       │
│       ├── core/                           # Core Engine
│       │   ├── __init__.py
│       │   ├── engine.py                   # Main orchestrator (fire workflow)
│       │   ├── topic_parser.py             # Topic input parsing (URL, file, text → TopicKnowledge)
│       │   ├── content_generator.py        # Content generation orchestrator (per-platform)
│       │   ├── publisher.py                # Parallel publishing engine (asyncio.gather)
│       │   └── hooks.py                    # Pre-publish and post-publish hook system
│       │
│       ├── adapters/                       # Platform Adapters
│       │   ├── __init__.py                 # Adapter auto-discovery and registration
│       │   ├── base.py                     # BaseAdapter ABC, APIAdapter, BrowserAdapter
│       │   ├── registry.py                 # AdapterRegistry class
│       │   │
│       │   ├── api/                        # API-based adapters
│       │   │   ├── __init__.py
│       │   │   ├── reddit.py               # Reddit adapter (PRAW)
│       │   │   ├── devto.py                # Dev.to adapter (REST)
│       │   │   ├── twitter.py              # Twitter/X adapter (v2 REST)
│       │   │   ├── linkedin.py             # LinkedIn adapter (REST)
│       │   │   ├── hashnode.py             # Hashnode adapter (GraphQL)
│       │   │   └── medium.py               # Medium adapter (REST)
│       │   │
│       │   └── browser/                    # Browser-based adapters (Playwright)
│       │       ├── __init__.py
│       │       ├── hackernews.py           # Hacker News adapter
│       │       ├── producthunt.py          # Product Hunt adapter
│       │       ├── lobsters.py             # Lobsters adapter
│       │       └── indiehackers.py         # IndieHackers adapter
│       │
│       ├── llm/                            # LLM Provider Abstraction
│       │   ├── __init__.py
│       │   ├── base.py                     # LLMProvider ABC
│       │   ├── claude_provider.py          # Claude API implementation (anthropic SDK)
│       │   ├── ollama_provider.py          # Ollama implementation (ollama SDK)
│       │   ├── factory.py                  # Provider factory (config → instance)
│       │   └── prompts.py                  # Shared prompt utilities (system prompts, formatting)
│       │
│       ├── auth/                           # Credential Management
│       │   ├── __init__.py
│       │   ├── store.py                    # CredentialStore (Fernet encrypt/decrypt)
│       │   ├── resolver.py                 # Credential resolver (env vars > encrypted store)
│       │   └── fields.py                   # Per-platform credential field definitions
│       │
│       ├── config/                         # Configuration Loading
│       │   ├── __init__.py
│       │   ├── loader.py                   # YAML config loader with Pydantic validation
│       │   ├── defaults.py                 # Default configuration values
│       │   └── paths.py                    # Path resolution (~/.content-cannon/...)
│       │
│       ├── campaigns/                      # Campaign Management
│       │   ├── __init__.py
│       │   ├── manager.py                  # Campaign CRUD (create, load, update, list)
│       │   └── serializer.py               # Campaign JSON serialization/deserialization
│       │
│       ├── models/                         # Pydantic Data Models
│       │   ├── __init__.py                 # Re-export all models
│       │   ├── topic.py                    # TopicKnowledge, TopicInputType
│       │   ├── content.py                  # GeneratedContent, ThreadTweet
│       │   ├── platform_config.py          # PlatformConfig and platform-specific subclasses
│       │   ├── culture.py                  # CultureProfile, CultureExample, AntiPattern
│       │   ├── publish.py                  # PublishResult
│       │   ├── campaign.py                 # Campaign, CampaignStatus
│       │   ├── credentials.py              # CredentialStore and per-platform credential models
│       │   └── config.py                   # AppConfig, LLMConfig, PublishingConfig
│       │
│       └── plugins/                        # Plugin System
│           ├── __init__.py
│           ├── loader.py                   # Plugin discovery (entry_points + directory scan)
│           └── template.py                 # Base template/docs for plugin developers
│
├── culture_profiles/                       # Platform Culture Guides (YAML)
│   ├── reddit.yaml                         # Reddit culture profile
│   ├── devto.yaml                          # Dev.to culture profile
│   ├── twitter.yaml                        # Twitter/X culture profile
│   ├── linkedin.yaml                       # LinkedIn culture profile
│   ├── hashnode.yaml                       # Hashnode culture profile
│   ├── medium.yaml                         # Medium culture profile
│   ├── hackernews.yaml                     # Hacker News culture profile
│   ├── producthunt.yaml                    # Product Hunt culture profile
│   ├── lobsters.yaml                       # Lobsters culture profile
│   └── indiehackers.yaml                   # IndieHackers culture profile
│
├── templates/                              # Content Generation Templates (YAML)
│   ├── reddit_text.yaml                    # Reddit text post template
│   ├── reddit_link.yaml                    # Reddit link post template
│   ├── devto_article.yaml                  # Dev.to article template
│   ├── twitter_thread.yaml                 # Twitter thread template
│   ├── twitter_single.yaml                 # Twitter single tweet template
│   ├── linkedin_post.yaml                  # LinkedIn post template
│   ├── hashnode_article.yaml               # Hashnode blog post template
│   ├── medium_article.yaml                 # Medium article template
│   ├── hackernews_show.yaml                # Hacker News "Show HN" template
│   ├── hackernews_link.yaml                # Hacker News link submission template
│   ├── producthunt_launch.yaml             # Product Hunt launch prep template
│   ├── lobsters_link.yaml                  # Lobsters link submission template
│   └── indiehackers_post.yaml              # IndieHackers post template
│
├── tests/                                  # Test Suite
│   ├── __init__.py
│   ├── conftest.py                         # Shared fixtures (mock LLM, mock adapters, temp dirs)
│   │
│   ├── unit/                               # Unit Tests
│   │   ├── __init__.py
│   │   ├── test_topic_parser.py            # Topic parsing tests
│   │   ├── test_content_generator.py       # Content generation tests
│   │   ├── test_publisher.py               # Publishing engine tests
│   │   ├── test_credential_store.py        # Credential encryption/decryption tests
│   │   ├── test_credential_resolver.py     # Credential resolution (env > store) tests
│   │   ├── test_config_loader.py           # Config loading and validation tests
│   │   ├── test_campaign_manager.py        # Campaign CRUD tests
│   │   ├── test_adapter_registry.py        # Plugin discovery/registration tests
│   │   ├── test_hooks.py                   # Hook system tests
│   │   │
│   │   ├── models/                         # Model validation tests
│   │   │   ├── __init__.py
│   │   │   ├── test_topic_model.py
│   │   │   ├── test_content_model.py
│   │   │   ├── test_campaign_model.py
│   │   │   ├── test_culture_model.py
│   │   │   └── test_config_model.py
│   │   │
│   │   ├── llm/                            # LLM provider tests
│   │   │   ├── __init__.py
│   │   │   ├── test_claude_provider.py
│   │   │   ├── test_ollama_provider.py
│   │   │   └── test_llm_factory.py
│   │   │
│   │   └── adapters/                       # Adapter unit tests (mocked HTTP/browser)
│   │       ├── __init__.py
│   │       ├── test_reddit.py
│   │       ├── test_devto.py
│   │       ├── test_twitter.py
│   │       ├── test_linkedin.py
│   │       ├── test_hashnode.py
│   │       ├── test_medium.py
│   │       ├── test_hackernews.py
│   │       ├── test_producthunt.py
│   │       ├── test_lobsters.py
│   │       └── test_indiehackers.py
│   │
│   ├── integration/                        # Integration Tests
│   │   ├── __init__.py
│   │   ├── test_fire_flow.py              # Full fire command flow (mocked APIs)
│   │   ├── test_preview_flow.py           # Full preview flow
│   │   ├── test_auth_flow.py              # Auth add/verify/list flow
│   │   ├── test_campaign_flow.py          # Campaign list/retry flow
│   │   └── test_config_flow.py            # Config init/show flow
│   │
│   ├── cli/                                # CLI Tests (Click CliRunner)
│   │   ├── __init__.py
│   │   ├── test_fire_cmd.py
│   │   ├── test_preview_cmd.py
│   │   ├── test_auth_cmd.py
│   │   ├── test_campaign_cmd.py
│   │   ├── test_config_cmd.py
│   │   └── test_platforms_cmd.py
│   │
│   └── fixtures/                           # Test Fixtures & Data
│       ├── sample_config.yaml              # Sample valid config
│       ├── sample_topic_knowledge.json     # Sample TopicKnowledge
│       ├── sample_campaign.json            # Sample Campaign
│       ├── culture_profiles/               # Test culture profiles
│       │   └── test_platform.yaml
│       └── templates/                      # Test content templates
│           └── test_platform.yaml
│
├── docker/                                 # Docker Configuration
│   ├── Dockerfile                          # Production image
│   ├── Dockerfile.dev                      # Development image (includes dev deps)
│   ├── docker-compose.yaml                 # Compose with Ollama sidecar
│   ├── .dockerignore                       # Docker build exclusions
│   └── entrypoint.sh                       # Container entrypoint script
│
├── docs/                                   # Documentation (developer-facing)
│   ├── getting-started.md                  # Quick start guide
│   ├── configuration.md                    # Configuration reference
│   ├── adapters.md                         # Adapter development guide
│   ├── plugins.md                          # Plugin development guide
│   ├── culture-profiles.md                 # Culture profile authoring guide
│   └── troubleshooting.md                  # Common issues and solutions
│
├── scripts/                                # Development & CI scripts
│   ├── install-playwright.sh               # Install Playwright browsers
│   ├── generate-lock.sh                    # Generate requirements lock file
│   └── validate-culture-profiles.py        # Validate all culture profile YAMLs
│
├── .github/                                # GitHub configuration
│   └── workflows/
│       ├── ci.yaml                         # CI pipeline (lint, type-check, test)
│       └── release.yaml                    # Release pipeline (build, publish to PyPI)
│
├── .gitignore                              # Git ignore rules
├── .pre-commit-config.yaml                 # Pre-commit hooks (ruff, mypy)
└── ruff.toml                               # Ruff linter/formatter configuration
```

**Total: ~115 files**

---

## File Descriptions by Module

### `src/content_cannon/` — Package Root

| File | Purpose | Key Contents |
|---|---|---|
| `__init__.py` | Package metadata | `__version__ = "0.1.0"` |
| `constants.py` | App-wide constants | `APP_NAME`, `DEFAULT_CONFIG_DIR`, `EXIT_*` codes, `ENV_PREFIX` |
| `exceptions.py` | Exception hierarchy | `ContentCannonError` base, `ConfigError`, `AuthError`, `PublishError`, `LLMError`, `AdapterError` |

### `src/content_cannon/cli/` — CLI Layer

| File | Purpose | Key Exports |
|---|---|---|
| `main.py` | Entry point | `cli` Click group with global options, subcommand registration |
| `fire.py` | Fire command | `fire()` — parse topic, generate, preview, publish |
| `preview.py` | Preview command | `preview()` — parse topic, generate for one platform, display |
| `auth.py` | Auth commands | `auth` group with `add`, `verify`, `list` subcommands |
| `campaign.py` | Campaign commands | `campaign` group with `list`, `retry` subcommands |
| `config_cmd.py` | Config commands | `config` group with `init`, `show` subcommands |
| `platforms.py` | Platform commands | `platforms` group with `list`, `test` subcommands |
| `formatters.py` | Rich formatters | `format_preview_panel()`, `format_results_table()`, `format_campaign_table()` |

### `src/content_cannon/core/` — Core Engine

| File | Purpose | Key Exports |
|---|---|---|
| `engine.py` | Main orchestrator | `ContentEngine` — coordinates topic parsing, generation, publishing |
| `topic_parser.py` | Input parsing | `TopicParser` — URL fetching, file reading, LLM extraction to `TopicKnowledge` |
| `content_generator.py` | Content generation | `ContentGenerator` — loads culture profile + template, calls LLM per platform |
| `publisher.py` | Parallel publisher | `Publisher` — `asyncio.gather()` with semaphore for browser adapters |
| `hooks.py` | Hook system | `HookRunner` — execute pre-publish and post-publish callable hooks |

### `src/content_cannon/adapters/` — Platform Adapters

| File | Purpose | Adapter Type |
|---|---|---|
| `base.py` | Abstract interfaces | `BaseAdapter`, `APIAdapter`, `BrowserAdapter` ABCs |
| `registry.py` | Adapter registry | `AdapterRegistry` — discover, register, lookup adapters |
| `api/reddit.py` | Reddit | API (PRAW) — `submit()` to configured subreddits |
| `api/devto.py` | Dev.to | API (REST) — `POST /api/articles` |
| `api/twitter.py` | Twitter/X | API (REST v2) — single tweet or thread via reply chain |
| `api/linkedin.py` | LinkedIn | API (REST) — `POST /v2/posts` |
| `api/hashnode.py` | Hashnode | API (GraphQL) — `publishPost` mutation |
| `api/medium.py` | Medium | API (REST) — `POST /v1/users/{id}/posts` |
| `browser/hackernews.py` | Hacker News | Browser — login, navigate to /submit, fill form |
| `browser/producthunt.py` | Product Hunt | Browser — login, navigate to /posts/new |
| `browser/lobsters.py` | Lobsters | Browser — login, navigate to /stories/new |
| `browser/indiehackers.py` | IndieHackers | Browser — login, navigate to post form |

### `src/content_cannon/llm/` — LLM Providers

| File | Purpose | Key Exports |
|---|---|---|
| `base.py` | Provider interface | `LLMProvider` ABC with `generate()`, `is_available()` |
| `claude_provider.py` | Claude API | `ClaudeProvider` — uses `anthropic` SDK |
| `ollama_provider.py` | Ollama local | `OllamaProvider` — uses `ollama` SDK |
| `factory.py` | Provider factory | `create_provider(config) -> LLMProvider` |
| `prompts.py` | Prompt utilities | `build_system_prompt()`, `build_extraction_prompt()`, `build_generation_prompt()` |

### `src/content_cannon/auth/` — Credential Management

| File | Purpose | Key Exports |
|---|---|---|
| `store.py` | Encrypted storage | `CredentialStore` — Fernet encrypt/decrypt, read/write `credentials.enc` |
| `resolver.py` | Credential resolution | `CredentialResolver` — env vars > encrypted store, per-platform |
| `fields.py` | Field definitions | `PLATFORM_CREDENTIAL_FIELDS` — which fields each platform needs, help URLs |

### `src/content_cannon/config/` — Configuration

| File | Purpose | Key Exports |
|---|---|---|
| `loader.py` | Config loading | `load_config(path) -> AppConfig` with Pydantic validation |
| `defaults.py` | Default values | `DEFAULT_CONFIG` dict, `generate_default_config_yaml()` |
| `paths.py` | Path resolution | `get_config_dir()`, `get_config_path()`, `get_campaigns_dir()` |

### `src/content_cannon/campaigns/` — Campaign Management

| File | Purpose | Key Exports |
|---|---|---|
| `manager.py` | Campaign CRUD | `CampaignManager` — create, load, update, list, delete campaigns |
| `serializer.py` | Serialization | `save_campaign()`, `load_campaign()` — JSON read/write |

### `src/content_cannon/models/` — Data Models

| File | Purpose | Models Defined |
|---|---|---|
| `topic.py` | Topic knowledge | `TopicKnowledge`, `TopicInputType` |
| `content.py` | Generated content | `GeneratedContent`, `ThreadTweet` |
| `platform_config.py` | Platform configs | `PlatformConfig`, `RedditConfig`, `DevtoConfig`, etc. |
| `culture.py` | Culture profiles | `CultureProfile`, `CultureExample`, `AntiPattern` |
| `publish.py` | Publish results | `PublishResult` |
| `campaign.py` | Campaigns | `Campaign`, `CampaignStatus` |
| `credentials.py` | Credentials | `CredentialStore`, `RedditCredentials`, etc. |
| `config.py` | App config | `AppConfig`, `LLMConfig`, `PublishingConfig` |

### `src/content_cannon/plugins/` — Plugin System

| File | Purpose | Key Exports |
|---|---|---|
| `loader.py` | Plugin discovery | `discover_plugins()` — entry_points scan |
| `template.py` | Developer template | Docstring-as-documentation for plugin developers |

---

## `pyproject.toml` Structure

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "content-cannon"
version = "0.1.0"
description = "Cross-platform content distribution from your terminal"
readme = "README.md"
license = "MIT"
requires-python = ">=3.11"
authors = [
    { name = "Content Cannon Contributors" },
]
keywords = ["cli", "content", "publishing", "cross-platform", "automation"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Environment :: Console",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Topic :: Software Development :: Libraries",
    "Topic :: Internet",
]

dependencies = [
    "click~=8.1.7",
    "rich~=13.9.4",
    "rich-click~=1.8.4",
    "httpx~=0.27.2",
    "praw~=7.8.1",
    "gql[httpx]~=3.5.0",
    "playwright~=1.49.1",
    "anthropic~=0.39.0",
    "ollama~=0.4.4",
    "cryptography~=43.0.3",
    "pydantic~=2.10.3",
    "pydantic-settings~=2.7.0",
    "pyyaml~=6.0.2",
]

[project.optional-dependencies]
dev = [
    "pytest~=8.3.4",
    "pytest-asyncio~=0.24.0",
    "pytest-cov~=6.0.0",
    "pytest-mock~=3.14.0",
    "pytest-playwright~=0.5.2",
    "respx~=0.21.1",
    "ruff~=0.8.3",
    "mypy~=1.13.0",
    "pre-commit~=4.0.1",
]

[project.scripts]
content-cannon = "content_cannon.cli.main:cli"

[project.entry-points."content_cannon.adapters"]
# Built-in adapters are discovered via directory scan.
# External plugins register here:
# my_platform = "my_package.adapter:Adapter"

[tool.hatch.build.targets.wheel]
packages = ["src/content_cannon"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.ruff]
target-version = "py311"
line-length = 100
src = ["src"]

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "A", "C4", "SIM", "TCH"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true
plugins = ["pydantic.mypy"]
```

---

## Docker Configuration

### `docker/Dockerfile`

```dockerfile
FROM python:3.12-slim-bookworm AS base

# Install system dependencies for Playwright
RUN apt-get update && apt-get install -y --no-install-recommends \
    libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 \
    libcups2 libdrm2 libdbus-1-3 libxkbcommon0 \
    libatspi2.0-0 libxcomposite1 libxdamage1 libxfixes3 \
    libxrandr2 libgbm1 libpango-1.0-0 libcairo2 libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd --create-home --shell /bin/bash cannon
USER cannon
WORKDIR /home/cannon

# Install Python dependencies
COPY --chown=cannon:cannon pyproject.toml README.md ./
COPY --chown=cannon:cannon src/ src/
RUN pip install --user --no-cache-dir .

# Install Playwright browsers
RUN python -m playwright install chromium

# Copy culture profiles and templates
COPY --chown=cannon:cannon culture_profiles/ culture_profiles/
COPY --chown=cannon:cannon templates/ templates/

ENTRYPOINT ["content-cannon"]
```

### `docker/docker-compose.yaml`

```yaml
version: "3.8"

services:
  content-cannon:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    volumes:
      - cannon-data:/home/cannon/.content-cannon
    environment:
      - CC_ANTHROPIC_API_KEY=${CC_ANTHROPIC_API_KEY}
      - CC_LLM_PROVIDER=${CC_LLM_PROVIDER:-claude}
    depends_on:
      - ollama

  ollama:
    image: ollama/ollama:latest
    volumes:
      - ollama-models:/root/.ollama
    ports:
      - "11434:11434"

volumes:
  cannon-data:
  ollama-models:
```

---

## BRD Requirement Coverage Matrix

Every BRD requirement maps to specific files in this structure:

| Requirement | Files |
|---|---|
| FR-001 (Topic input) | `cli/fire.py`, `core/topic_parser.py`, `models/topic.py` |
| FR-002 (Research) | `core/topic_parser.py`, `llm/prompts.py` |
| FR-003 (Platform content) | `core/content_generator.py`, `culture_profiles/*.yaml`, `templates/*.yaml` |
| FR-004 (Preview) | `cli/preview.py`, `cli/formatters.py`, `adapters/base.py` (`preview()`) |
| FR-005 (Publish) | `cli/fire.py`, `core/publisher.py` |
| FR-006 (Dry run) | `cli/fire.py` (`--dry-run` flag) |
| FR-010 (API adapters) | `adapters/api/*.py` |
| FR-011 (Browser adapters) | `adapters/browser/*.py` |
| FR-012 (Common interface) | `adapters/base.py` |
| FR-013 (YAML config) | `config/loader.py`, `models/platform_config.py`, `schemas/config-schema.yaml` |
| FR-020 (LLM generation) | `llm/base.py`, `llm/claude_provider.py`, `llm/ollama_provider.py` |
| FR-021 (Culture profiles) | `culture_profiles/*.yaml`, `models/culture.py` |
| FR-022 (Content templates) | `templates/*.yaml`, `core/content_generator.py` |
| FR-023 (Canonical URL) | `models/content.py` (`canonical_url`), `cli/fire.py` (`--canonical-url`) |
| FR-030 (Encrypted creds) | `auth/store.py`, `models/credentials.py` |
| FR-031 (Auth CLI) | `cli/auth.py`, `auth/resolver.py` |
| FR-032 (Env var creds) | `auth/resolver.py` |
| FR-040 (Save campaigns) | `campaigns/manager.py`, `models/campaign.py` |
| FR-041 (Re-run campaigns) | `cli/campaign.py` (`retry`), `campaigns/manager.py` |
| FR-042 (Campaign history) | `cli/campaign.py` (`list`), `campaigns/manager.py` |
| FR-043 (Scheduling) | `core/hooks.py` (hook-based cron integration — V2) |
| FR-050 (Plugin system) | `plugins/loader.py`, `adapters/registry.py` |
| FR-051 (Custom profiles) | `config/loader.py` (user profile path override) |
| FR-052 (Hook system) | `core/hooks.py` |
| US-001 | `cli/fire.py` (single command flow) |
| US-002 | `culture_profiles/*.yaml`, `core/content_generator.py` |
| US-003 | `cli/preview.py`, `cli/formatters.py` |
| US-004 | `cli/auth.py`, `auth/store.py` |
| US-005 | `cli/fire.py` (`--dry-run`) |
| US-006 | `cli/campaign.py` (`retry`) |
| US-007 | `plugins/loader.py`, `adapters/base.py` |
| US-008 | `llm/ollama_provider.py` |
| US-009 | `config/loader.py`, `models/platform_config.py` |
| US-010 | `core/topic_parser.py` (accepts any topic type) |
| AC-001-010 | Covered by corresponding FR implementations above |
