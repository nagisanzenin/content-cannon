# CLI Specification — Content Cannon

## Binary Name

```
content-cannon
```

Installed via `pip install content-cannon` or `pipx install content-cannon`.
The entry point is defined in `pyproject.toml`:

```toml
[project.scripts]
content-cannon = "content_cannon.cli.main:cli"
```

---

## Global Options

These options are available on all commands:

| Option | Type | Default | Description |
|---|---|---|---|
| `--config` | PATH | `~/.content-cannon/config.yaml` | Path to configuration file |
| `--verbose` / `-v` | FLAG | `false` | Enable verbose output (debug logging) |
| `--quiet` / `-q` | FLAG | `false` | Suppress all output except errors |
| `--no-color` | FLAG | `false` | Disable colored terminal output |
| `--version` | FLAG | — | Show version and exit |
| `--help` | FLAG | — | Show help and exit |

```
$ content-cannon --version
Content Cannon v0.1.0

$ content-cannon --help
Usage: content-cannon [OPTIONS] COMMAND [ARGS]...

  Cross-platform content distribution from your terminal.

Options:
  --config PATH   Path to config file [default: ~/.content-cannon/config.yaml]
  -v, --verbose   Enable verbose output
  -q, --quiet     Suppress non-error output
  --no-color      Disable colored output
  --version       Show version
  --help          Show this message and exit

Commands:
  fire       Generate and publish content across platforms
  preview    Generate and preview content without publishing
  auth       Manage platform credentials
  campaign   View and manage past campaigns
  config     Initialize and manage configuration
  platforms  List and test platform adapters
```

---

## Commands

### 1. `content-cannon fire`

**Purpose**: The main command. Generates platform-tailored content and publishes to all configured platforms.

**Maps to**: FR-001, FR-003, FR-005, FR-006, US-001, US-005, AC-001, AC-010

```
Usage: content-cannon fire [OPTIONS] TOPIC

  Generate and publish content across platforms.

  TOPIC can be:
    - A URL (https://github.com/user/project)
    - A file path (./README.md, /path/to/article.md)
    - Free text ("My new CLI tool for cross-platform publishing")

Arguments:
  TOPIC  The topic to generate content about  [required]

Options:
  --platforms TEXT     Comma-separated platform list [default: all enabled]
  --dry-run           Generate and preview without publishing
  --confirm / --no-confirm  Prompt for confirmation before publishing [default: --confirm]
  --canonical-url URL Set canonical URL for cross-posted content
  --campaign-name TEXT  Name for this campaign [default: auto-generated]
  --llm-provider TEXT   Override LLM provider [claude|ollama]
  --temperature FLOAT   Override LLM temperature [default: from config]
  --headed              Run browser adapters in headed mode (visible browser)
  --help                Show this message and exit
```

**Behavior**:
1. Parse the topic input (URL, file, or text)
2. Load credentials for requested platforms
3. Generate TopicKnowledge via LLM
4. Generate platform-specific content for each platform via LLM
5. Display preview of all generated content
6. If `--dry-run`: stop here, save campaign as "draft"
7. If `--confirm` (default): prompt "Publish to N platforms? [y/N]"
8. Publish to all platforms in parallel
9. Display results table
10. Save campaign to disk

**Example Output**:

```
$ content-cannon fire "https://github.com/user/content-cannon" --platforms=reddit,devto,hn

Parsing topic...
  Source: https://github.com/user/content-cannon
  Extracted: 8 facts, 5 features, 3 value propositions

Generating content for 3 platforms...
  reddit ............ done (1.2s)
  devto ............. done (1.8s)
  hn ................ done (0.9s)

╭─ Reddit: r/programming ────────────────────────────────────────────╮
│ Title: Content Cannon – CLI tool for cross-platform content        │
│        distribution                                                │
│                                                                    │
│ I built a CLI tool that takes a topic (URL, markdown, or text)     │
│ and generates platform-native content for 10+ platforms. Each      │
│ post is tailored to the platform's culture — no copy-paste spam.   │
│                                                                    │
│ Key features:                                                      │
│ - Culture-aware generation (knows HN hates hype, Reddit hates...  │
│                                                                    │
│ Tags: — | Type: text | Subreddit: r/programming                    │
╰────────────────────────────────────────────────────────────────────╯

╭─ Dev.to ───────────────────────────────────────────────────────────╮
│ Title: How I Built Content Cannon: Automating Cross-Platform       │
│        Content Distribution                                        │
│                                                                    │
│ ## What is Content Cannon?                                         │
│ ...                                                                │
│                                                                    │
│ Tags: opensource, cli, python, productivity                        │
╰────────────────────────────────────────────────────────────────────╯

╭─ Hacker News ──────────────────────────────────────────────────────╮
│ Title: Show HN: Content Cannon – Cross-platform content            │
│        distribution CLI                                            │
│ URL:   https://github.com/user/content-cannon                      │
╰────────────────────────────────────────────────────────────────────╯

Publish to 3 platforms? [y/N]: y

Publishing...
  reddit      ✓  https://reddit.com/r/programming/comments/abc123  (2.3s)
  devto       ✓  https://dev.to/user/how-i-built-content-cannon    (1.8s)
  hn          ✓  https://news.ycombinator.com/item?id=12345        (4.5s)

Campaign saved: 2026-03-04_content-cannon_a1b2c3
  To retry failed platforms: content-cannon campaign retry a1b2c3
```

**Error Case**:

```
$ content-cannon fire "My project" --platforms=reddit,twitter

Publishing...
  reddit      ✓  https://reddit.com/r/SideProject/comments/xyz  (2.1s)
  twitter     ✗  Rate limit exceeded (429). Retry after 900s.    (0.3s)

1 of 2 platforms failed.
Campaign saved: 2026-03-04_my-project_d4e5f6
  To retry: content-cannon campaign retry d4e5f6 --platform=twitter
```

---

### 2. `content-cannon preview`

**Purpose**: Generate content for a single platform and display it. No publishing.

**Maps to**: FR-004, US-003, AC-006

```
Usage: content-cannon preview [OPTIONS] TOPIC

  Generate and preview content for a specific platform.

Arguments:
  TOPIC  The topic to generate content about  [required]

Options:
  --platform TEXT    Platform to preview [default: reddit]
  --format TEXT      Output format: rich (default), plain, json, markdown
  --llm-provider TEXT  Override LLM provider [claude|ollama]
  --help            Show this message and exit
```

**Example Output**:

```
$ content-cannon preview "My new Rust web framework" --platform=twitter --format=rich

╭─ Twitter/X Thread ────────────────────────────────────────────────╮
│                                                                    │
│ Tweet 1/4 (241 chars):                                             │
│ I just released a new Rust web framework that compiles routes      │
│ at build time. Zero runtime overhead for routing.                  │
│                                                                    │
│ Here's what makes it different:                                    │
│                                                                    │
│ Tweet 2/4 (267 chars):                                             │
│ Compile-time route validation means you catch 404-prone typos      │
│ before your code ever runs. The router is a zero-cost abstraction. │
│                                                                    │
│ Tweet 3/4 (189 chars):                                             │
│ Benchmarks: 2.3x faster than Actix-web for simple routes.          │
│ Memory usage: 40% lower than Axum.                                 │
│                                                                    │
│ Tweet 4/4 (156 chars):                                             │
│ Try it: github.com/user/rustrouter                                 │
│ Star if you find it useful.                                        │
│                                                                    │
│ Total: 4 tweets | 853 chars                                        │
╰────────────────────────────────────────────────────────────────────╯
```

```
$ content-cannon preview "My project" --platform=devto --format=json
{
  "platform": "devto",
  "title": "How I Built My Project: A Developer's Journey",
  "body": "## Introduction\n...",
  "tags": ["opensource", "webdev", "productivity"],
  "canonical_url": null,
  "char_count": 2847,
  "estimated_read_time": "6 min"
}
```

---

### 3. `content-cannon auth add`

**Purpose**: Add credentials for a platform. Prompts interactively for platform-specific fields.

**Maps to**: FR-030, FR-031, US-004, AC-005

```
Usage: content-cannon auth add [OPTIONS] PLATFORM

  Add or update credentials for a platform.

Arguments:
  PLATFORM  Platform name (reddit, devto, twitter, linkedin, hashnode,
            medium, hn, producthunt, lobsters, indiehackers)  [required]

Options:
  --help  Show this message and exit
```

**Example Output**:

```
$ content-cannon auth add reddit

Adding credentials for Reddit.
  Required: client_id, client_secret, username, password
  Get these from: https://www.reddit.com/prefs/apps

  Client ID: ••••••••••••••
  Client Secret: ••••••••••••••••••••••••••
  Username: my_reddit_user
  Password: ••••••••••

  Verifying credentials... ✓ Authenticated as u/my_reddit_user
  Credentials saved (encrypted).
```

```
$ content-cannon auth add devto

Adding credentials for Dev.to.
  Required: api_key
  Get these from: https://dev.to/settings/extensions

  API Key: ••••••••••••••••••••••••

  Verifying credentials... ✓ Authenticated as @username
  Credentials saved (encrypted).
```

**Platform Credential Fields**:

| Platform | Fields | Docs URL |
|---|---|---|
| reddit | `client_id`, `client_secret`, `username`, `password` | reddit.com/prefs/apps |
| devto | `api_key` | dev.to/settings/extensions |
| twitter | `api_key`, `api_secret`, `access_token`, `access_secret` | developer.twitter.com |
| linkedin | `access_token` | linkedin.com/developers |
| hashnode | `api_token`, `publication_id` | hashnode.com/settings/developer |
| medium | `integration_token` | medium.com/me/settings |
| hn | `username`, `password` | news.ycombinator.com |
| producthunt | `email`, `password` | producthunt.com |
| lobsters | `email`, `password` | lobste.rs |
| indiehackers | `email`, `password` | indiehackers.com |

---

### 4. `content-cannon auth verify`

**Purpose**: Verify credentials for one or all platforms.

**Maps to**: FR-031

```
Usage: content-cannon auth verify [OPTIONS] [PLATFORM]

  Verify stored credentials are valid.

Arguments:
  PLATFORM  Specific platform to verify (optional — verifies all if omitted)

Options:
  --help  Show this message and exit
```

**Example Output**:

```
$ content-cannon auth verify

Verifying credentials...

  Platform       Status    Identity
  ─────────────  ────────  ──────────────────
  reddit         ✓ valid   u/my_reddit_user
  devto          ✓ valid   @mydevto
  twitter        ✗ INVALID Token expired (401)
  linkedin       ✓ valid   John Doe
  hashnode       ✓ valid   @myhashnode
  medium         ○ not set —
  hn             ✓ valid   my_hn_user
  producthunt    ○ not set —
  lobsters       ○ not set —
  indiehackers   ○ not set —

7 configured, 6 valid, 1 invalid, 3 not configured
```

```
$ content-cannon auth verify twitter

Verifying Twitter credentials...
  ✗ INVALID: OAuth token expired. Re-run: content-cannon auth add twitter
```

---

### 5. `content-cannon auth list`

**Purpose**: List all configured credentials (names only, never show values).

**Maps to**: FR-031, AC-005

```
Usage: content-cannon auth list [OPTIONS]

  List configured platform credentials.

Options:
  --help  Show this message and exit
```

**Example Output**:

```
$ content-cannon auth list

Configured Credentials
  (values are encrypted — showing field names only)

  Platform       Fields                                    Source
  ─────────────  ────────────────────────────────────────  ──────────
  reddit         client_id, client_secret, username, pwd   encrypted
  devto          api_key                                   encrypted
  twitter        api_key, api_secret, access_token, ...    env vars
  linkedin       access_token                              encrypted
  hashnode       api_token, publication_id                 encrypted
  medium         —                                         —
  hn             username, password                        encrypted
  producthunt    —                                         —
  lobsters       —                                         —
  indiehackers   —                                         —

5 platforms configured via encrypted store
1 platform configured via environment variables
4 platforms not configured
```

---

### 6. `content-cannon campaign list`

**Purpose**: List past campaigns with status summary.

**Maps to**: FR-042

```
Usage: content-cannon campaign list [OPTIONS]

  List past campaigns.

Options:
  --limit INT      Number of campaigns to show [default: 20]
  --status TEXT     Filter by status: all, success, partial, failed, draft [default: all]
  --help           Show this message and exit
```

**Example Output**:

```
$ content-cannon campaign list

Campaigns (most recent first)

  ID        Date        Topic                         Platforms  Status
  ────────  ──────────  ────────────────────────────  ─────────  ────────
  a1b2c3    2026-03-04  Content Cannon launch         8/10 ✓     partial
  d4e5f6    2026-03-03  My Rust framework             10/10 ✓    success
  g7h8i9    2026-03-01  Blog post: async patterns     0/5        draft

3 campaigns found
```

---

### 7. `content-cannon campaign retry`

**Purpose**: Retry failed platform publishes from a previous campaign.

**Maps to**: FR-041, US-006, AC-007

```
Usage: content-cannon campaign retry [OPTIONS] CAMPAIGN_ID

  Retry failed platforms from a previous campaign.

Arguments:
  CAMPAIGN_ID  Campaign ID to retry  [required]

Options:
  --platform TEXT    Retry specific platform only (can be repeated)
  --regenerate      Regenerate content before retrying [default: reuse existing]
  --help            Show this message and exit
```

**Example Output**:

```
$ content-cannon campaign retry a1b2c3 --platform=twitter

Loading campaign a1b2c3...
  Topic: Content Cannon launch
  Twitter status: FAILED (Rate limit exceeded)
  Using saved content (regenerate with --regenerate)

Publishing to twitter...
  twitter  ✓  https://twitter.com/user/status/123456  (1.2s)

Campaign a1b2c3 updated: 9/10 platforms successful
```

```
$ content-cannon campaign retry a1b2c3

Loading campaign a1b2c3...
  Topic: Content Cannon launch
  Failed platforms: twitter, producthunt

Publishing 2 platforms...
  twitter       ✓  https://twitter.com/user/status/123456  (1.2s)
  producthunt   ✗  CAPTCHA detected. Use --headed flag.    (8.3s)

Campaign a1b2c3 updated: 9/10 platforms successful
  Still failing: producthunt
  Try: content-cannon campaign retry a1b2c3 --platform=producthunt --headed
```

---

### 8. `content-cannon config init`

**Purpose**: Initialize configuration directory and files.

**Maps to**: FR-030, FR-013

```
Usage: content-cannon config init [OPTIONS]

  Initialize Content Cannon configuration.

  Creates ~/.content-cannon/ directory with:
    - config.yaml (default configuration)
    - master.key (encryption key)

Options:
  --force   Overwrite existing configuration [default: false]
  --help    Show this message and exit
```

**Example Output**:

```
$ content-cannon config init

Initializing Content Cannon...
  Created: ~/.content-cannon/
  Created: ~/.content-cannon/config.yaml
  Created: ~/.content-cannon/master.key (0600)
  Created: ~/.content-cannon/campaigns/
  Created: ~/.content-cannon/browser_state/

Configuration initialized. Next steps:
  1. Edit config: ~/.content-cannon/config.yaml
  2. Add credentials: content-cannon auth add reddit
  3. Test a platform: content-cannon platforms test reddit
  4. Fire away: content-cannon fire "Your topic here"
```

---

### 9. `content-cannon config show`

**Purpose**: Display current configuration.

**Maps to**: FR-013, US-009

```
Usage: content-cannon config show [OPTIONS]

  Show current configuration.

Options:
  --format TEXT    Output format: rich (default), yaml, json
  --help           Show this message and exit
```

**Example Output**:

```
$ content-cannon config show

Configuration: ~/.content-cannon/config.yaml

  LLM Provider
  ─────────────────────────────────
  Provider:     claude
  Model:        claude-sonnet-4-20250514
  Temperature:  0.7
  Max Tokens:   4096

  Platforms (6 enabled, 4 disabled)
  ─────────────────────────────────
  ✓ reddit        subreddits: programming, SideProject | type: text
  ✓ devto         tags: opensource, ai, productivity
  ✓ twitter       thread: true
  ✓ linkedin      (default settings)
  ✓ hashnode      (default settings)
  ✗ medium        (disabled)
  ✓ hn            prefix: Show HN
  ✗ producthunt   (disabled)
  ✗ lobsters      (disabled)
  ✗ indiehackers  (disabled)
```

---

### 10. `content-cannon platforms list`

**Purpose**: List all available platform adapters (built-in and plugins).

**Maps to**: FR-050

```
Usage: content-cannon platforms list [OPTIONS]

  List all available platform adapters.

Options:
  --help  Show this message and exit
```

**Example Output**:

```
$ content-cannon platforms list

Available Platforms

  Platform       Type      Source     Status       Auth
  ─────────────  ────────  ────────  ───────────  ─────
  reddit         API       built-in  ✓ enabled    ✓ configured
  devto          API       built-in  ✓ enabled    ✓ configured
  twitter        API       built-in  ✓ enabled    ✗ not set
  linkedin       API       built-in  ✓ enabled    ✓ configured
  hashnode       API       built-in  ✓ enabled    ✓ configured
  medium         API       built-in  ✗ disabled   ✗ not set
  hn             Browser   built-in  ✓ enabled    ✓ configured
  producthunt    Browser   built-in  ✗ disabled   ✗ not set
  lobsters       Browser   built-in  ✗ disabled   ✗ not set
  indiehackers   Browser   built-in  ✗ disabled   ✗ not set
  mastodon       API       plugin    ✓ enabled    ✓ configured

11 platforms (7 enabled, 4 disabled)
```

---

### 11. `content-cannon platforms test`

**Purpose**: Test connectivity to a specific platform (does not publish).

**Maps to**: FR-012

```
Usage: content-cannon platforms test [OPTIONS] PLATFORM

  Test connectivity and authentication for a platform.

Arguments:
  PLATFORM  Platform to test  [required]

Options:
  --headed    Run browser test in headed mode (visible browser)
  --help      Show this message and exit
```

**Example Output**:

```
$ content-cannon platforms test reddit

Testing Reddit adapter...
  ✓ Credentials loaded
  ✓ API authentication successful (u/my_reddit_user)
  ✓ Subreddit r/programming accessible
  ✓ Subreddit r/SideProject accessible
  ✓ Write permissions confirmed
  ✓ Rate limit status: 58/60 requests remaining

All checks passed. Reddit adapter is ready.
```

```
$ content-cannon platforms test hn

Testing Hacker News adapter...
  ✓ Credentials loaded
  ✓ Launching headless browser
  ✓ Login successful (user: my_hn_user)
  ✓ Submit page accessible
  ✓ Session cookies saved

All checks passed. Hacker News adapter is ready.
```

```
$ content-cannon platforms test twitter

Testing Twitter adapter...
  ✓ Credentials loaded
  ✗ API authentication failed: 401 Unauthorized
    Error: Invalid or expired token
    Fix: content-cannon auth add twitter

1 check failed. Twitter adapter is NOT ready.
```

---

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success — all operations completed |
| `1` | Partial failure — some platforms failed to publish |
| `2` | Full failure — no platforms published successfully |
| `3` | Configuration error — invalid config, missing credentials |
| `4` | Input error — invalid topic, unknown platform |
| `5` | LLM error — provider unavailable or generation failed |

---

## Environment Variables

All environment variables are prefixed with `CC_` (Content Cannon).

### Credential Override Variables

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

### Configuration Override Variables

| Variable | Purpose | Default |
|---|---|---|
| `CC_CONFIG_PATH` | Override config file path | `~/.content-cannon/config.yaml` |
| `CC_LLM_PROVIDER` | Override LLM provider | from config |
| `CC_LLM_MODEL` | Override LLM model | from config |
| `CC_ANTHROPIC_API_KEY` | Claude API key | — |
| `CC_OLLAMA_HOST` | Ollama server URL | `http://localhost:11434` |
| `CC_LOG_LEVEL` | Logging level | `INFO` |
| `CC_DATA_DIR` | Override data directory | `~/.content-cannon` |

---

## Shell Completion

Content Cannon supports shell completion via Click's built-in mechanism:

```bash
# Bash
eval "$(_CONTENT_CANNON_COMPLETE=bash_source content-cannon)"

# Zsh
eval "$(_CONTENT_CANNON_COMPLETE=zsh_source content-cannon)"

# Fish
_CONTENT_CANNON_COMPLETE=fish_source content-cannon | source
```

Completions are provided for:
- Command names and subcommands
- Platform names (for `--platform` and positional `PLATFORM` arguments)
- Campaign IDs (for `campaign retry`)
- File paths (for `TOPIC` when it looks like a path)
