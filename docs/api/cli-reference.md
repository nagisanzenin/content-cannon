# CLI Reference -- Content Cannon

Complete reference for every CLI command and option in Content Cannon v0.1.0.

## Binary

```
content-cannon
```

Installed via `pip install content-cannon` or `pipx install content-cannon`. Entry point defined in `pyproject.toml`:

```toml
[project.scripts]
content-cannon = "content_cannon.cli.main:cli"
```

---

## Global Options

These options are available on every command and subcommand.

| Option | Type | Default | Description |
|---|---|---|---|
| `--config PATH` | Path | `~/.content-cannon/config.yaml` | Path to configuration file |
| `-v` / `--verbose` | Flag | `false` | Enable verbose output |
| `-q` / `--quiet` | Flag | `false` | Suppress non-error output |
| `--no-color` | Flag | `false` | Disable colored terminal output |
| `--version` | Flag | -- | Show version and exit |
| `--help` | Flag | -- | Show help and exit |

```
$ content-cannon --version
Content Cannon, version 0.1.0

$ content-cannon --help
Usage: content-cannon [OPTIONS] COMMAND [ARGS]...

  Cross-platform content distribution from your terminal.

Options:
  --config PATH   Path to config file [default: ~/.content-cannon/config.yaml]
  -v, --verbose   Enable verbose output
  -q, --quiet     Suppress non-error output
  --no-color      Disable colored output
  --version       Show the version and exit.
  --help          Show this message and exit.

Commands:
  fire       Generate and publish content across platforms.
  preview    Generate and preview content for a specific platform.
  auth       Manage platform credentials.
  campaign   View and manage past campaigns.
  config     Initialize and manage configuration.
  platforms  List and test platform adapters.
```

---

## `content-cannon fire`

**Generate and publish content across platforms.** This is the main command. It parses a topic, generates platform-tailored content using the configured LLM, shows a preview, and publishes to all enabled platforms in parallel.

### Synopsis

```
content-cannon fire [OPTIONS] TOPIC
```

### Arguments

| Argument | Required | Description |
|---|---|---|
| `TOPIC` | Yes | The topic to generate content about. Can be a URL (`https://...`), a local file path (`./README.md`), or free text (`"My new CLI tool"`). |

### Options

| Option | Type | Default | Description |
|---|---|---|---|
| `--platforms TEXT` | String | all enabled | Comma-separated list of platform names to target |
| `--dry-run` | Flag | `false` | Generate and preview without publishing |
| `--confirm` / `--no-confirm` | Flag | `--confirm` | Whether to prompt for confirmation before publishing |
| `--canonical-url URL` | String | from config | Set canonical URL for cross-posted content |
| `--campaign-name TEXT` | String | auto-generated | Human-readable name for this campaign |
| `--llm-provider TEXT` | String | from config | Override LLM provider: `claude` or `ollama` |
| `--temperature FLOAT` | Float | from config | Override LLM temperature (0.0 to 2.0) |
| `--headed` | Flag | `false` | Run browser adapters in headed mode (visible browser window) |

### Behavior

1. Parse the topic input (detect URL, file, or text)
2. Load configuration and resolve credentials
3. Send topic to LLM for knowledge extraction (produces `TopicKnowledge`)
4. Generate content for each target platform using culture profiles
5. Display content preview for each platform
6. If `--dry-run`: stop here, save campaign as draft
7. If `--confirm` (default): prompt "Publish to N platforms? [y/N]"
8. Publish to all platforms in parallel via `asyncio.gather()`
9. Display results table with URLs or error messages
10. Save campaign to `~/.content-cannon/campaigns/`

### Exit Codes

| Code | Condition |
|---|---|
| 0 | All platforms published successfully |
| 1 | Some platforms failed (partial success) |
| 2 | All platforms failed |

### Examples

```bash
# Publish a GitHub project to all enabled platforms
content-cannon fire "https://github.com/user/project"

# Target specific platforms with a text topic
content-cannon fire "My new CLI tool for deployment automation" --platforms=reddit,devto,twitter

# Dry run -- generate and preview only
content-cannon fire "https://myblog.com/article" --dry-run

# Set a canonical URL for cross-posted articles
content-cannon fire ./README.md --canonical-url="https://myblog.com/post" --platforms=devto,hashnode,medium

# Use Ollama for offline content generation
content-cannon fire "My project" --llm-provider=ollama --temperature=0.5

# Skip confirmation prompt for automation
content-cannon fire "My project" --no-confirm --quiet

# Debug browser adapters with visible browser
content-cannon fire "My project" --platforms=hn,producthunt --headed

# Named campaign for easier retrieval
content-cannon fire "Launch day" --campaign-name="v1.0 launch"
```

### Example Output

```
$ content-cannon fire "https://github.com/user/project" --platforms=reddit,devto,hn

Parsing topic...
  Source: url
  Extracted: 8 facts, 5 features, 3 value propositions

Generating content for 3 platforms...

+-- Reddit ---------------------------------------------------------------+
| Title: My Project -- a CLI tool for automating deployments              |
|                                                                         |
| I built a CLI tool that automates multi-cloud deployments...            |
| ...                                                                     |
|                                                                         |
| 1847 chars | markdown                                                   |
+-------------------------------------------------------------------------+

+-- Dev.to ---------------------------------------------------------------+
| Title: How I Built My Project: Automating Multi-Cloud Deployments       |
|                                                                         |
| ## What is My Project?                                                  |
| ...                                                                     |
|                                                                         |
| 3214 chars | markdown                                                   |
+-------------------------------------------------------------------------+

+-- Hacker News ----------------------------------------------------------+
| Title: Show HN: My Project -- Multi-cloud deployment automation CLI     |
| URL:   https://github.com/user/project                                  |
|                                                                         |
| 89 chars | plain_text                                                   |
+-------------------------------------------------------------------------+

Publish to 3 platforms? [y/N]: y

Publishing...
  reddit          OK  https://reddit.com/r/programming/comments/abc123  (2.3s)
  devto           OK  https://dev.to/user/how-i-built-my-project        (1.8s)
  hn              OK  https://news.ycombinator.com/item?id=12345         (4.5s)

Campaign saved: a1b2c3
```

---

## `content-cannon preview`

**Generate and preview content for a single platform.** Does not publish. Useful for testing how content will look on a specific platform.

### Synopsis

```
content-cannon preview [OPTIONS] TOPIC
```

### Arguments

| Argument | Required | Description |
|---|---|---|
| `TOPIC` | Yes | URL, file path, or free text description |

### Options

| Option | Type | Default | Description |
|---|---|---|---|
| `--platform TEXT` | String | `reddit` | Platform to preview |
| `--format TEXT` | Choice | `rich` | Output format: `rich`, `plain`, `json`, `markdown` |
| `--llm-provider TEXT` | String | from config | Override LLM provider |

### Output Formats

- **`rich`** (default): Rendered Rich panel with formatting, colors, and metadata
- **`plain`**: Raw text output with title, body, and tags
- **`json`**: Structured JSON with all content fields (useful for scripting)
- **`markdown`**: Markdown-formatted output

### Examples

```bash
# Preview Reddit post with Rich formatting
content-cannon preview "My open source project" --platform=reddit

# Preview Dev.to article as JSON for scripting
content-cannon preview "My project" --platform=devto --format=json

# Preview Twitter thread as plain text
content-cannon preview "My project" --platform=twitter --format=plain

# Preview Hacker News submission as markdown
content-cannon preview "https://github.com/user/repo" --platform=hn --format=markdown
```

### JSON Output Example

```bash
$ content-cannon preview "My project" --platform=devto --format=json
```

```json
{
  "platform": "devto",
  "title": "How I Built My Project: A Developer's Journey",
  "body": "## Introduction\n\nI recently built...",
  "tags": ["opensource", "webdev", "productivity"],
  "canonical_url": null,
  "char_count": 2847,
  "estimated_read_time": "2.8 min"
}
```

---

## `content-cannon auth`

**Manage platform credentials.** Subcommands: `add`, `verify`, `list`.

### `content-cannon auth add [PLATFORM]`

Add or update credentials for a platform. Prompts interactively for each required field. Secret fields (API keys, passwords) use masked input.

```
Arguments:
  PLATFORM    Platform name (optional if --all is used)

Options:
  --all       Add credentials for all platforms (batch mode)
```

Available platform names: `reddit`, `devto`, `twitter`, `linkedin`, `hashnode`, `medium`, `hn`, `producthunt`, `lobsters`, `indiehackers`.

**Examples:**

```bash
# Add Reddit credentials
content-cannon auth add reddit

# Add credentials for all platforms (with skip option)
content-cannon auth add --all

# Show available platforms
content-cannon auth add
```

**Interactive Output:**

```
$ content-cannon auth add reddit

Adding credentials for Reddit.
  Required: client_id, client_secret, username, password
  Get these from: https://www.reddit.com/prefs/apps

  OAuth2 Client ID: ••••••••••••••
  OAuth2 Client Secret: ••••••••••••••••••••••••••
  Reddit username: my_reddit_user
  Reddit password: ••••••••••

  OK Credentials saved for reddit.
```

### `content-cannon auth verify [PLATFORM]`

Verify that stored credentials are valid and have the required permissions. If `PLATFORM` is omitted, all platforms are verified.

```
Arguments:
  PLATFORM    Specific platform to verify (optional -- verifies all if omitted)
```

**Examples:**

```bash
# Verify all platforms
content-cannon auth verify

# Verify a specific platform
content-cannon auth verify reddit
```

**Output:**

```
$ content-cannon auth verify

Verifying credentials...

Platform          Status      Identity
reddit            valid       Authenticated
devto             valid       Authenticated
twitter           INVALID     Check credentials
linkedin          not set     -
hashnode          valid       Authenticated
medium            not set     -
hn                valid       Authenticated
producthunt       not set     -
lobsters          not set     -
indiehackers      not set     -

4 configured, 3 valid, 1 invalid, 6 not configured
```

### `content-cannon auth list`

List configured platform credentials. Shows field names and source (encrypted store or environment variables). Never displays credential values.

**Example:**

```bash
$ content-cannon auth list

Configured Credentials
  (values are encrypted -- showing field names only)

Platform          Fields                                      Source
reddit            client_id, client_secret, username, password encrypted
devto             api_key                                      encrypted
twitter           api_key, api_secret, access_token, access_secret env vars
linkedin          -                                            -
hashnode          api_token, publication_id                    encrypted
medium            -                                            -
hn                username, password                           encrypted
producthunt       -                                            -
lobsters          -                                            -
indiehackers      -                                            -

3 via encrypted store, 1 via environment variables, 6 not configured
```

---

## `content-cannon campaign`

**View and manage past campaigns.** Subcommands: `list`, `retry`.

### `content-cannon campaign list`

List past campaigns with status and summary.

```
Options:
  --limit INT     Number of campaigns to show [default: 20]
  --status TEXT    Filter: all, success, partial, failed, draft [default: all]
```

**Examples:**

```bash
# List recent campaigns
content-cannon campaign list

# List only failed campaigns
content-cannon campaign list --status=failed

# Show last 5 campaigns
content-cannon campaign list --limit=5
```

**Output:**

```
$ content-cannon campaign list

                  Campaigns (most recent first)
ID        Date          Topic                           Platforms  Status
a1b2c3    2026-03-04    Content Cannon launch           8/10       partial
d4e5f6    2026-03-03    My Rust framework               5/5        success
g7h8i9    2026-03-01    Blog post: async patterns       0/5        draft

3 campaigns found
```

### `content-cannon campaign retry CAMPAIGN_ID`

Retry failed platforms from a previous campaign. By default, retries all failed platforms using the saved generated content.

```
Arguments:
  CAMPAIGN_ID     Campaign ID to retry [required]

Options:
  --platform TEXT  Retry specific platform(s) only (can be repeated)
  --regenerate    Regenerate content before retrying [default: reuse saved]
```

**Examples:**

```bash
# Retry all failed platforms
content-cannon campaign retry a1b2c3

# Retry a specific platform
content-cannon campaign retry a1b2c3 --platform twitter

# Retry multiple specific platforms
content-cannon campaign retry a1b2c3 --platform twitter --platform producthunt

# Regenerate content before retrying
content-cannon campaign retry a1b2c3 --regenerate
```

**Output:**

```
$ content-cannon campaign retry a1b2c3 --platform twitter

Loading campaign a1b2c3...
  Topic: Content Cannon launch
  Retrying: twitter
  Using saved content (regenerate with --regenerate)

Publishing 1 platforms...
  twitter         OK  https://twitter.com/user/status/123456  (1.2s)

Campaign a1b2c3 updated: 9/10 platforms successful
```

---

## `content-cannon config`

**Initialize and manage configuration.** Subcommands: `init`, `show`.

### `content-cannon config init`

Initialize the Content Cannon configuration directory. Creates `~/.content-cannon/` with a default `config.yaml`, encryption master key, and directories for campaigns and browser state.

```
Options:
  --force    Overwrite existing configuration [default: false]
```

**Examples:**

```bash
# First-time initialization
content-cannon config init

# Reinitialize (overwrite everything)
content-cannon config init --force
```

**Output:**

```
$ content-cannon config init

Initializing Content Cannon...
  OK Created: /home/user/.content-cannon/
  OK Created: /home/user/.content-cannon/config.yaml
  OK Created: /home/user/.content-cannon/master.key (0600)
  OK Created: /home/user/.content-cannon/campaigns/
  OK Created: /home/user/.content-cannon/browser_state/

Configuration initialized. Next steps:
  1. Edit config: /home/user/.content-cannon/config.yaml
  2. Add credentials: content-cannon auth add reddit
  3. Test a platform: content-cannon platforms test reddit
  4. Fire away: content-cannon fire "Your topic here"
```

### `content-cannon config show`

Display the current configuration. Supports multiple output formats.

```
Options:
  --format TEXT    Output format: rich (default), yaml, json
```

**Examples:**

```bash
# Show formatted config
content-cannon config show

# Export as YAML
content-cannon config show --format=yaml

# Export as JSON (useful for scripting)
content-cannon config show --format=json
```

**Output (rich):**

```
$ content-cannon config show

Configuration: /home/user/.content-cannon/config.yaml

  LLM Provider
  Provider:     claude
  Model:        claude-sonnet-4-20250514
  Temperature:  0.7
  Max Tokens:   4096

  Platforms (6 enabled, 4 disabled)
  OK reddit           subreddits: programming, SideProject
  OK devto            tags: opensource, productivity, python
  OK twitter          thread: true
  OK linkedin         (default settings)
  OK hashnode         (default settings)
   X medium           (default settings)
  OK hn               submission_type: show
   X producthunt      (default settings)
   X lobsters         (default settings)
   X indiehackers     (default settings)
```

---

## `content-cannon platforms`

**List and test platform adapters.** Subcommands: `list`, `test`.

### `content-cannon platforms list`

List all available platform adapters, including built-in and plugin adapters.

**Output:**

```
$ content-cannon platforms list

Available Platforms

Platform          Type        Source      Status       Auth
reddit            API         built-in    enabled      configured
devto             API         built-in    enabled      configured
twitter           API         built-in    enabled      not set
linkedin          API         built-in    enabled      configured
hashnode          API         built-in    enabled      configured
medium            API         built-in    disabled     not set
hn                Browser     built-in    enabled      configured
producthunt       Browser     built-in    disabled     not set
lobsters          Browser     built-in    disabled     not set
indiehackers      Browser     built-in    disabled     not set

10 platforms (6 enabled, 4 disabled)
```

### `content-cannon platforms test PLATFORM`

Test connectivity and authentication for a specific platform. Loads credentials, authenticates, and validates access without publishing.

```
Arguments:
  PLATFORM    Platform to test [required]

Options:
  --headed    Run browser test in headed mode (visible browser)
```

**Examples:**

```bash
# Test an API platform
content-cannon platforms test reddit

# Test a browser platform with visible browser for debugging
content-cannon platforms test hn --headed
```

**Output:**

```
$ content-cannon platforms test reddit

Testing reddit adapter...

  OK Credentials loaded
  OK Authentication initialized
  OK Credential validation passed

All checks passed. reddit adapter is ready.
```

```
$ content-cannon platforms test twitter

Testing twitter adapter...

  X No credentials configured
  > Fix: content-cannon auth add twitter
```

---

## Exit Codes

| Code | Constant | Meaning |
|---|---|---|
| 0 | `EXIT_SUCCESS` | All operations completed successfully |
| 1 | `EXIT_PARTIAL_FAILURE` | Some platforms failed to publish |
| 2 | `EXIT_FULL_FAILURE` | No platforms published successfully |
| 3 | `EXIT_CONFIG_ERROR` | Configuration or credential error |
| 4 | `EXIT_INPUT_ERROR` | Invalid topic input or unknown platform |
| 5 | `EXIT_LLM_ERROR` | LLM provider unavailable or generation failed |

---

## Environment Variables

### Credential variables

Pattern: `CC_{PLATFORM}_{FIELD}` (all uppercase).

| Variable | Platform | Field |
|---|---|---|
| `CC_REDDIT_CLIENT_ID` | reddit | client_id |
| `CC_REDDIT_CLIENT_SECRET` | reddit | client_secret |
| `CC_REDDIT_USERNAME` | reddit | username |
| `CC_REDDIT_PASSWORD` | reddit | password |
| `CC_DEVTO_API_KEY` | devto | api_key |
| `CC_TWITTER_API_KEY` | twitter | api_key |
| `CC_TWITTER_API_SECRET` | twitter | api_secret |
| `CC_TWITTER_ACCESS_TOKEN` | twitter | access_token |
| `CC_TWITTER_ACCESS_SECRET` | twitter | access_secret |
| `CC_LINKEDIN_ACCESS_TOKEN` | linkedin | access_token |
| `CC_HASHNODE_API_TOKEN` | hashnode | api_token |
| `CC_HASHNODE_PUBLICATION_ID` | hashnode | publication_id |
| `CC_MEDIUM_INTEGRATION_TOKEN` | medium | integration_token |
| `CC_HN_USERNAME` | hn | username |
| `CC_HN_PASSWORD` | hn | password |
| `CC_PRODUCTHUNT_EMAIL` | producthunt | email |
| `CC_PRODUCTHUNT_PASSWORD` | producthunt | password |
| `CC_LOBSTERS_EMAIL` | lobsters | email |
| `CC_LOBSTERS_PASSWORD` | lobsters | password |
| `CC_INDIEHACKERS_EMAIL` | indiehackers | email |
| `CC_INDIEHACKERS_PASSWORD` | indiehackers | password |

### Configuration variables

| Variable | Purpose | Default |
|---|---|---|
| `CC_CONFIG_PATH` | Override config file path | `~/.content-cannon/config.yaml` |
| `CC_DATA_DIR` | Override data directory | `~/.content-cannon` |
| `CC_LLM_PROVIDER` | Override LLM provider | from config |
| `CC_LLM_MODEL` | Override LLM model | from config |
| `CC_ANTHROPIC_API_KEY` | Claude API key (also reads `ANTHROPIC_API_KEY`) | -- |
| `CC_OLLAMA_HOST` | Ollama server URL | `http://localhost:11434` |

---

## Shell Completion

Content Cannon supports shell completion via Click's built-in mechanism:

```bash
# Bash (add to ~/.bashrc)
eval "$(_CONTENT_CANNON_COMPLETE=bash_source content-cannon)"

# Zsh (add to ~/.zshrc)
eval "$(_CONTENT_CANNON_COMPLETE=zsh_source content-cannon)"

# Fish (add to ~/.config/fish/config.fish)
_CONTENT_CANNON_COMPLETE=fish_source content-cannon | source
```

---

## Common Workflows

### First-time setup

```bash
content-cannon config init
content-cannon auth add reddit
content-cannon auth add devto
content-cannon auth verify
content-cannon platforms test reddit
content-cannon platforms test devto
```

### Publishing a project

```bash
content-cannon fire "https://github.com/user/project" --dry-run
# Review the previews
content-cannon fire "https://github.com/user/project"
```

### Retrying after partial failure

```bash
content-cannon campaign list --status=partial
content-cannon campaign retry a1b2c3
```

### CI/CD pipeline

```bash
export CC_ANTHROPIC_API_KEY="sk-..."
export CC_REDDIT_CLIENT_ID="..."
export CC_REDDIT_CLIENT_SECRET="..."
export CC_REDDIT_USERNAME="..."
export CC_REDDIT_PASSWORD="..."
export CC_DEVTO_API_KEY="..."

content-cannon fire "https://github.com/user/project" \
  --platforms=reddit,devto \
  --no-confirm \
  --quiet
```

### Offline generation with Ollama

```bash
ollama pull llama3.1:8b
content-cannon preview "My project" --llm-provider=ollama --platform=reddit
content-cannon fire "My project" --llm-provider=ollama
```
