# Content Cannon

**Cross-platform content distribution from your terminal.**

Content Cannon is a Python CLI tool that takes a topic -- a URL, a file, or plain text -- and generates platform-native content for 10+ platforms using LLM-powered generation. Each post is tailored to the platform's culture, audience, and formatting conventions, then published in parallel with a single command.

```
$ content-cannon fire "https://github.com/user/my-project" --platforms=reddit,devto,hn

Parsing topic...
  Source: url
  Extracted: 8 facts, 5 features, 3 value propositions

Generating content for 3 platforms...

+-- Reddit: r/programming -----------------------------------------------+
| Title: My Project -- a CLI tool for cross-platform content distribution |
|                                                                         |
| I built a CLI tool that takes a topic and generates platform-native     |
| content for 10+ platforms...                                            |
+-------------------------------------------------------------------------+

+-- Dev.to ---------------------------------------------------------------+
| Title: How I Built My Project: Automating Cross-Platform Distribution   |
|                                                                         |
| ## What is My Project?                                                  |
| ...                                                                     |
+-------------------------------------------------------------------------+

+-- Hacker News ----------------------------------------------------------+
| Title: Show HN: My Project -- Cross-platform content distribution CLI   |
| URL:   https://github.com/user/my-project                              |
+-------------------------------------------------------------------------+

Publish to 3 platforms? [y/N]: y

Publishing...
  reddit      OK  https://reddit.com/r/programming/comments/abc123  (2.3s)
  devto       OK  https://dev.to/user/how-i-built-my-project        (1.8s)
  hn          OK  https://news.ycombinator.com/item?id=12345         (4.5s)

Campaign saved: a1b2c3
```

## Features

- **10 built-in platforms**: Reddit, Dev.to, Twitter/X, LinkedIn, Hashnode, Medium, Hacker News, Product Hunt, Lobsters, IndieHackers
- **Culture-aware generation**: Each platform has a culture profile that teaches the LLM the audience expectations, tone, formatting rules, and anti-patterns
- **Multiple input types**: Pass a URL (fetched and analyzed), a file path (read locally), or free-text description
- **LLM providers**: Claude API (cloud, highest quality) or Ollama (local, fully offline)
- **Parallel publishing**: All platforms publish concurrently via asyncio with browser adapter concurrency limiting
- **Campaign tracking**: Every run is saved as a campaign. Retry failed platforms without regenerating content
- **Encrypted credential storage**: All API keys and tokens are Fernet-encrypted at rest with 0600 file permissions
- **Environment variable override**: Supply credentials via `CC_*` env vars for CI/CD pipelines
- **Plugin system**: Add custom platform adapters via Python entry points -- no core code changes needed
- **Dry run mode**: Generate and preview content without publishing
- **Rich terminal UI**: Formatted previews, tables, and progress indicators via Rich

## Installation

### From PyPI

```bash
pip install content-cannon
```

### From source

```bash
git clone https://github.com/user/content-cannon.git
cd content-cannon/services/content-cannon
pip install -e ".[dev]"
```

### Install Playwright browsers (required for browser-based platforms)

```bash
playwright install chromium
```

### System requirements

| Requirement | Minimum | Recommended |
|---|---|---|
| Python | 3.11 | 3.12 |
| OS | macOS 12+, Ubuntu 22.04+, Windows 10+ | macOS 14+, Ubuntu 24.04 |
| RAM | 2 GB | 4 GB (Playwright browsers use memory) |
| Disk | 500 MB (including Playwright browsers) | 1 GB |

## Quick Start

### 1. Initialize configuration

```bash
content-cannon config init
```

This creates `~/.content-cannon/` with a default `config.yaml`, an encryption master key, and directories for campaigns and browser state.

### 2. Add credentials for your platforms

```bash
# Interactive credential wizard for a single platform
content-cannon auth add reddit

# Or batch-configure all platforms
content-cannon auth add --all
```

### 3. Edit your configuration

Open `~/.content-cannon/config.yaml` and enable/disable platforms, set subreddits, tags, and other per-platform settings.

### 4. Fire away

```bash
# Publish to all enabled platforms
content-cannon fire "My new open source project for automating deployments"

# Publish to specific platforms only
content-cannon fire "https://github.com/user/project" --platforms=reddit,devto,hn

# Preview without publishing
content-cannon fire "My project idea" --dry-run

# Preview for a single platform in JSON format
content-cannon preview "My project" --platform=devto --format=json
```

## Configuration

Content Cannon uses a YAML configuration file at `~/.content-cannon/config.yaml`.

### Default configuration

```yaml
# LLM Provider
llm:
  provider: claude                    # "claude" or "ollama"
  model: claude-sonnet-4-20250514
  temperature: 0.7
  max_tokens: 4096
  ollama_host: http://localhost:11434 # Only used when provider is "ollama"

# Publishing Behavior
publishing:
  parallel: true                      # Publish to platforms concurrently
  max_browser_concurrency: 2          # Max simultaneous browser instances
  confirm_before_publish: true        # Prompt before publishing
  save_campaigns: true                # Save campaign records to disk
  headed_browser: false               # Show browser window for browser adapters

# Platform Configuration
platforms:
  reddit:
    enabled: true
    settings:
      subreddits:
        - programming
        - SideProject
      post_type: text           # "text" or "link"
    delay_seconds: 2.0

  devto:
    enabled: true
    settings:
      tags:
        - opensource
        - productivity
        - python
      published: true           # true = publish immediately, false = save as draft
    canonical_url_enabled: true

  twitter:
    enabled: true
    settings:
      thread: true              # Auto-thread if content exceeds 280 chars
      include_hashtags: false
      include_link: true

  linkedin:
    enabled: true
    settings:
      visibility: PUBLIC        # "PUBLIC" or "CONNECTIONS"

  hashnode:
    enabled: true
    settings:
      enable_table_of_contents: true
    canonical_url_enabled: true

  medium:
    enabled: false
    settings:
      publish_status: draft     # "public", "draft", or "unlisted"
      tags:
        - programming
        - software-development

  hn:
    enabled: true
    settings:
      submission_type: show     # "show" (Show HN), "link", or "ask" (Ask HN)

  producthunt:
    enabled: false
    settings:
      tagline_max_length: 60

  lobsters:
    enabled: false
    settings:
      tags: []

  indiehackers:
    enabled: false
    settings: {}
```

### Environment variable overrides

All environment variables use the `CC_` prefix.

| Variable | Purpose | Default |
|---|---|---|
| `CC_CONFIG_PATH` | Override config file path | `~/.content-cannon/config.yaml` |
| `CC_DATA_DIR` | Override data directory | `~/.content-cannon` |
| `CC_LLM_PROVIDER` | Override LLM provider | from config |
| `CC_LLM_MODEL` | Override LLM model | from config |
| `CC_ANTHROPIC_API_KEY` | Claude API key | -- |
| `CC_OLLAMA_HOST` | Ollama server URL | `http://localhost:11434` |

### Using Ollama for offline generation

```bash
# Install Ollama: https://ollama.com
ollama pull llama3.1:8b

# Set in config.yaml:
#   llm:
#     provider: ollama
#     model: llama3.1:8b

# Or override via CLI:
content-cannon fire "My topic" --llm-provider=ollama
```

## Authentication

Content Cannon supports two credential sources. Environment variables take precedence over the encrypted store.

### Encrypted credential store

Credentials are encrypted with Fernet (AES-128-CBC + HMAC) using a master key generated during `config init`. All credential files have 0600 permissions.

```bash
# Add credentials interactively
content-cannon auth add reddit

# Verify credentials are valid
content-cannon auth verify reddit

# List configured credentials (shows field names only, never values)
content-cannon auth list
```

### Environment variables

For CI/CD or automation, supply credentials via environment variables using the pattern `CC_{PLATFORM}_{FIELD}`:

```bash
export CC_REDDIT_CLIENT_ID="your_client_id"
export CC_REDDIT_CLIENT_SECRET="your_client_secret"
export CC_REDDIT_USERNAME="your_username"
export CC_REDDIT_PASSWORD="your_password"
export CC_DEVTO_API_KEY="your_api_key"
export CC_ANTHROPIC_API_KEY="your_claude_key"
```

### Per-platform setup

| Platform | Auth Type | Fields | Where to get credentials |
|---|---|---|---|
| Reddit | OAuth2 | `client_id`, `client_secret`, `username`, `password` | [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps) |
| Dev.to | API Key | `api_key` | [dev.to/settings/extensions](https://dev.to/settings/extensions) |
| Twitter/X | OAuth 1.0a | `api_key`, `api_secret`, `access_token`, `access_secret` | [developer.twitter.com](https://developer.twitter.com) |
| LinkedIn | OAuth2 | `access_token` | [linkedin.com/developers](https://linkedin.com/developers) |
| Hashnode | API Key | `api_token`, `publication_id` | [hashnode.com/settings/developer](https://hashnode.com/settings/developer) |
| Medium | Token | `integration_token` | [medium.com/me/settings](https://medium.com/me/settings) |
| Hacker News | Session | `username`, `password` | [news.ycombinator.com](https://news.ycombinator.com) |
| Product Hunt | Session | `email`, `password` | [producthunt.com](https://producthunt.com) |
| Lobsters | Session | `email`, `password` | [lobste.rs](https://lobste.rs) |
| IndieHackers | Session | `email`, `password` | [indiehackers.com](https://indiehackers.com) |

## CLI Reference

### Global options

```
--config PATH    Path to config file [default: ~/.content-cannon/config.yaml]
-v, --verbose    Enable verbose output
-q, --quiet      Suppress non-error output
--no-color       Disable colored output
--version        Show version and exit
--help           Show help and exit
```

### `content-cannon fire TOPIC`

Generate and publish content across platforms. The main command.

```
Arguments:
  TOPIC                  URL, file path, or free text description  [required]

Options:
  --platforms TEXT        Comma-separated platform list [default: all enabled]
  --dry-run              Generate and preview without publishing
  --confirm/--no-confirm Prompt for confirmation [default: --confirm]
  --canonical-url URL    Set canonical URL for cross-posted content
  --campaign-name TEXT   Name for this campaign
  --llm-provider TEXT    Override LLM provider [claude|ollama]
  --temperature FLOAT    Override LLM temperature
  --headed               Run browser adapters in headed mode
```

Examples:

```bash
# Publish a GitHub project to all enabled platforms
content-cannon fire "https://github.com/user/project"

# Target specific platforms
content-cannon fire "My new CLI tool" --platforms=reddit,devto,twitter

# Dry run with canonical URL
content-cannon fire ./README.md --dry-run --canonical-url="https://myblog.com/post"

# Use Ollama for local generation
content-cannon fire "My topic" --llm-provider=ollama --temperature=0.5

# Skip confirmation prompt
content-cannon fire "Launch day" --no-confirm
```

### `content-cannon preview TOPIC`

Generate and preview content for a single platform without publishing.

```
Arguments:
  TOPIC                URL, file path, or free text description  [required]

Options:
  --platform TEXT       Platform to preview [default: reddit]
  --format TEXT         Output format: rich, plain, json, markdown [default: rich]
  --llm-provider TEXT   Override LLM provider
```

Examples:

```bash
# Preview Reddit content with Rich formatting
content-cannon preview "My project" --platform=reddit

# Get JSON output for scripting
content-cannon preview "My project" --platform=devto --format=json

# Preview as plain text
content-cannon preview "My project" --platform=twitter --format=plain
```

### `content-cannon auth`

Manage platform credentials.

```bash
# Add credentials for a platform (interactive wizard)
content-cannon auth add reddit

# Add credentials for all platforms (batch mode)
content-cannon auth add --all

# Verify one platform
content-cannon auth verify reddit

# Verify all platforms
content-cannon auth verify

# List configured credentials (field names only)
content-cannon auth list
```

### `content-cannon campaign`

View and manage past campaigns.

```bash
# List recent campaigns
content-cannon campaign list

# List only failed campaigns
content-cannon campaign list --status=failed --limit=10

# Retry all failed platforms from a campaign
content-cannon campaign retry a1b2c3

# Retry a specific platform
content-cannon campaign retry a1b2c3 --platform twitter

# Retry with regenerated content
content-cannon campaign retry a1b2c3 --regenerate
```

### `content-cannon config`

Initialize and manage configuration.

```bash
# First-time setup
content-cannon config init

# Reinitialize (overwrite existing)
content-cannon config init --force

# Show current config (formatted)
content-cannon config show

# Export config as YAML
content-cannon config show --format=yaml

# Export config as JSON
content-cannon config show --format=json
```

### `content-cannon platforms`

List and test platform adapters.

```bash
# List all adapters (built-in and plugins)
content-cannon platforms list

# Test a platform's connectivity and credentials
content-cannon platforms test reddit

# Test a browser platform with visible browser
content-cannon platforms test hn --headed
```

## Platform Support

| Platform | Type | Adapter | Content Format | Key Features |
|---|---|---|---|---|
| Reddit | API | PRAW | Markdown | Subreddit targeting, text/link posts |
| Dev.to | API | REST | Markdown | Tags, series support, canonical URL |
| Twitter/X | API | REST v2 | Plain text | Auto-threading for long content |
| LinkedIn | API | REST | Plain text | Visibility control (public/connections) |
| Hashnode | API | GraphQL | Markdown | Table of contents, canonical URL |
| Medium | API | REST | Markdown/HTML | Draft/public/unlisted, tags |
| Hacker News | Browser | Playwright | Plain text | Show HN / Link / Ask HN submissions |
| Product Hunt | Browser | Playwright | Plain text | Tagline formatting |
| Lobsters | Browser | Playwright | Plain text | Tag-based categorization |
| IndieHackers | Browser | Playwright | Plain text | Group posting |

API platforms use direct HTTP requests (via httpx, PRAW, or gql). Browser platforms use Playwright for Chromium automation with encrypted session persistence.

## Plugin System

Content Cannon supports external platform adapters via Python entry points. A plugin is a standard Python package that provides an adapter class.

### Writing a custom adapter

1. Create a Python package with an adapter class:

```python
# my_cc_mastodon/adapter.py
from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult

class Adapter(APIAdapter):
    platform_name = "mastodon"
    display_name = "Mastodon"

    async def authenticate(self, credentials: dict) -> None:
        # Initialize your API client with credentials
        self._client = MastodonClient(
            access_token=credentials["access_token"],
            instance_url=credentials["instance_url"],
        )

    async def validate_credentials(self) -> bool:
        # Verify the credentials work
        try:
            await self._client.verify_credentials()
            return True
        except Exception:
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        # Publish content and return the result
        try:
            result = await self._client.post_status(content.body)
            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url=result["url"],
            )
        except Exception as e:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message=str(e),
            )

    def preview(self, content: GeneratedContent) -> str:
        # Return a Rich-formatted preview string
        return f"[bold]Toot:[/bold]\n{content.body[:500]}"
```

2. Register the adapter via entry points in `pyproject.toml`:

```toml
[project.entry-points."content_cannon.adapters"]
mastodon = "my_cc_mastodon.adapter:Adapter"
```

3. Optionally add a culture profile at `culture_profiles/mastodon.yaml` for LLM-aware content generation.

4. Install your package:

```bash
pip install my-cc-mastodon
```

5. Verify it appears:

```bash
content-cannon platforms list
# Shows: mastodon  API  plugin  enabled  ...
```

### Adapter base classes

- **`APIAdapter`**: For platforms with HTTP/GraphQL APIs. Provides `_sanitize_error()` for safe error messages and `close()` for httpx client cleanup.
- **`BrowserAdapter`**: For platforms requiring browser automation. Provides `_get_context()` for Playwright browser context management, encrypted session state persistence, and `_cleanup()` for resource release.

Both require implementing four abstract methods: `authenticate()`, `validate_credentials()`, `publish()`, and `preview()`.

## Architecture

Content Cannon follows a layered architecture:

```
CLI Layer (Click commands)
    |
Core Engine (orchestration)
    |
    +-- Topic Parser (URL/file/text -> TopicKnowledge via LLM)
    +-- Content Generator (TopicKnowledge -> GeneratedContent per platform)
    +-- Publisher (parallel asyncio.gather with browser semaphore)
    +-- Campaign Manager (save/load/retry campaigns as JSON)
    |
Adapter Layer
    +-- API Adapters (Reddit, Dev.to, Twitter, LinkedIn, Hashnode, Medium)
    +-- Browser Adapters (HN, Product Hunt, Lobsters, IndieHackers)
    +-- Plugin Adapters (via entry_points)
    |
Infrastructure
    +-- LLM Providers (Claude API, Ollama)
    +-- Auth System (Fernet encryption, env var resolution)
    +-- Config System (YAML config, Pydantic validation)
```

For detailed architecture documentation, see:
- [Architecture Decision Records](../../docs/architecture/architecture-decision-record.md)
- [System Diagrams](../../docs/architecture/system-diagram.md)
- [Tech Stack](../../docs/architecture/tech-stack.md)

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | All operations completed successfully |
| `1` | Partial failure -- some platforms failed to publish |
| `2` | Full failure -- no platforms published successfully |
| `3` | Configuration error -- invalid config or missing credentials |
| `4` | Input error -- invalid topic or unknown platform |
| `5` | LLM error -- provider unavailable or generation failed |

## Shell Completion

Content Cannon supports shell completion via Click:

```bash
# Bash
eval "$(_CONTENT_CANNON_COMPLETE=bash_source content-cannon)"

# Zsh
eval "$(_CONTENT_CANNON_COMPLETE=zsh_source content-cannon)"

# Fish
_CONTENT_CANNON_COMPLETE=fish_source content-cannon | source
```

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Set up the dev environment:
   ```bash
   cd services/content-cannon
   pip install -e ".[dev]"
   playwright install chromium
   ```
4. Run tests: `pytest`
5. Run linting: `ruff check src/ tests/`
6. Run type checking: `mypy src/`
7. Submit a pull request

See the [Developer Guide](../../docs/guides/developer-guide.md) for detailed development instructions.

## License

MIT
