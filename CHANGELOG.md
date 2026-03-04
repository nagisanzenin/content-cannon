# Changelog

All notable changes to Content Cannon are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-03-04

### Added

- **CLI framework** built on Click with Rich terminal UI for formatted output, tables, panels, and progress indicators.
- **`fire` command**: Main command to generate and publish content across platforms. Supports URL, file path, or free text as topic input. Options for `--dry-run`, `--platforms`, `--canonical-url`, `--campaign-name`, `--confirm/--no-confirm`, `--llm-provider`, `--temperature`, and `--headed`.
- **`preview` command**: Generate and preview content for a single platform in `rich`, `plain`, `json`, or `markdown` format without publishing.
- **`auth` command group**: Interactive credential management with `add`, `verify`, and `list` subcommands. Batch mode via `auth add --all`.
- **`campaign` command group**: Campaign history with `list` (filter by status) and `retry` (retry failed platforms with optional `--regenerate`).
- **`config` command group**: First-time setup via `config init` and configuration display via `config show` in `rich`, `yaml`, or `json` format.
- **`platforms` command group**: List all platform adapters via `platforms list` and test connectivity via `platforms test`.
- **10 built-in platform adapters**:
  - API adapters: Reddit (PRAW), Dev.to (REST), Twitter/X (REST v2), LinkedIn (REST), Hashnode (GraphQL via gql), Medium (REST).
  - Browser adapters: Hacker News, Product Hunt, Lobsters, IndieHackers (all via Playwright Chromium).
- **LLM provider abstraction** with two implementations:
  - Claude API via Anthropic SDK (cloud, default provider).
  - Ollama for local model inference (fully offline).
- **Culture profiles**: YAML-based platform culture guides that teach the LLM each platform's audience, tone, formatting, examples, and anti-patterns.
- **Topic parsing**: Automatic detection of input type (URL, file, text). URL content is fetched and analyzed. LLM extracts structured `TopicKnowledge` (name, facts, features, value propositions, audience, tech stack).
- **Content generation**: Platform-specific content generation using culture profiles and LLM. Twitter auto-threading for content exceeding 280 characters.
- **Parallel publishing**: All platforms publish concurrently via `asyncio.gather()` with configurable browser adapter concurrency limiting via semaphore.
- **Campaign tracking**: Every run is saved as a JSON campaign file in `~/.content-cannon/campaigns/`. Campaigns record topic knowledge, generated content, publish results, and timestamps.
- **Encrypted credential storage**: Fernet symmetric encryption (AES-128-CBC + HMAC) for all stored credentials. Master key and credential files created with 0600 permissions.
- **Environment variable credentials**: All credentials can be supplied via `CC_{PLATFORM}_{FIELD}` environment variables for CI/CD. Env vars take precedence over the encrypted store.
- **Browser session persistence**: Playwright browser state (cookies, localStorage) is encrypted at rest and reused across runs to avoid re-authentication.
- **Plugin system**: External platform adapters discoverable via Python `entry_points` (`content_cannon.adapters` group). Built-in adapters auto-discovered via directory scanning.
- **Pre-publish and post-publish hooks**: Extensible hook system for content modification before publishing and notifications after publishing.
- **YAML configuration**: Human-editable `config.yaml` with Pydantic validation. Per-platform settings (subreddits, tags, visibility, submission type, etc.).
- **Global CLI options**: `--config`, `--verbose`, `--quiet`, `--no-color`, `--version`.
- **Exit codes**: Distinct codes for success (0), partial failure (1), full failure (2), config error (3), input error (4), and LLM error (5).
- **Shell completion**: Click-based shell completion for Bash, Zsh, and Fish.
- **Error sanitization**: API adapter errors are automatically sanitized to prevent credential leakage in terminal output.

[0.1.0]: https://github.com/user/content-cannon/releases/tag/v0.1.0
