# Architecture Decision Records (ADRs)

## Content Cannon — Technical Architecture Decisions

---

## ADR-001: Python + Click for CLI Framework

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-001, FR-004, FR-005, FR-006, US-001, US-003, US-005

### Context

Content Cannon is a CLI-only tool targeting developers. We need a CLI framework that:
- Supports complex command hierarchies (nested subcommands like `auth add`, `campaign retry`)
- Provides type-safe argument parsing with validation
- Has a mature ecosystem and extensive documentation
- Works well with asyncio for parallel publishing
- Produces helpful auto-generated `--help` output

The tool will have approximately 12-15 distinct commands organized in groups (`fire`, `preview`, `auth`, `campaign`, `config`, `platforms`).

### Decision

Use **Python 3.11+** as the runtime with **Click** as the CLI framework, augmented by **Rich** for terminal UI (tables, panels, progress bars, syntax highlighting).

Click is chosen over alternatives because:
- Decorator-based command definition is concise and readable
- Built-in support for command groups, options, arguments, and types
- Native support for `--help` auto-generation at every level
- `click.testing.CliRunner` enables deterministic CLI testing
- Large adoption in Python ecosystem (Flask, pip, Terraform CDK all use Click)
- Composable — commands can be defined in separate files and registered to groups

Rich is paired for:
- Rendering platform content previews with syntax highlighting and panels
- Progress bars during parallel publishing
- Styled tables for campaign history and credential listing
- Markdown rendering in terminal

### Consequences

**Positive**:
- Developer-friendly decorator syntax reduces boilerplate
- Auto-generated help text keeps CLI documentation synchronized
- Rich integration provides polished terminal output without custom formatting code
- Click's Context object enables clean dependency injection (config, credentials)
- Established testing patterns with `CliRunner`

**Negative**:
- Click's async support is limited — requires `asyncio.run()` bridge in command handlers
- Click does not natively support shell completion for dynamic values (subreddit names, platform lists) without extensions
- Rich adds ~2MB to the dependency footprint

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **Typer** | Built on Click but adds Pydantic dependency for type hints. Marginal benefit over Click directly. Less mature plugin/extension ecosystem. |
| **argparse** | Standard library but verbose for complex command trees. No built-in group nesting. Manual help formatting. |
| **Fire** | Auto-generates CLI from functions/classes. Too magical — hard to control help text and validation precisely. |
| **Textual** | TUI framework (interactive terminal apps). Overkill for a CLI tool — we want single-command execution, not interactive sessions. |

---

## ADR-002: Adapter Pattern for Platform Abstraction

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-010, FR-011, FR-012, FR-050, US-007, AC-008

### Context

Content Cannon must publish to 10 platforms with fundamentally different integration styles:
- 6 platforms offer write APIs (REST, GraphQL, library wrappers)
- 4 platforms require browser automation (no public write API)

Each platform has unique content formatting, authentication, rate limits, and error modes. New platforms must be addable in under 30 minutes (AC-008). The system must support parallel publishing across all adapters (AC-010).

### Decision

Define a **BaseAdapter** abstract base class (ABC) with two concrete subclasses: **APIAdapter** and **BrowserAdapter**. Each platform implements one of these.

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

class BaseAdapter(ABC):
    """Base interface all platform adapters must implement."""

    platform_name: str
    platform_type: str  # "api" or "browser"

    @abstractmethod
    async def authenticate(self, credentials: dict) -> None:
        """Initialize authentication with platform credentials."""
        ...

    @abstractmethod
    async def validate_credentials(self) -> bool:
        """Verify that stored credentials are valid and have write access."""
        ...

    @abstractmethod
    async def generate_content(
        self,
        topic_knowledge: "TopicKnowledge",
        culture_profile: "CultureProfile",
        platform_config: "PlatformConfig",
        llm_provider: "LLMProvider",
    ) -> "GeneratedContent":
        """Generate platform-specific content from topic knowledge."""
        ...

    @abstractmethod
    async def publish(self, content: "GeneratedContent") -> "PublishResult":
        """Publish content to the platform. Returns result with URL or error."""
        ...

    @abstractmethod
    def preview(self, content: "GeneratedContent") -> str:
        """Return a Rich-formatted string for terminal preview."""
        ...

    def get_culture_profile_path(self) -> str:
        """Return path to this adapter's culture profile YAML."""
        return f"culture_profiles/{self.platform_name}.yaml"


class APIAdapter(BaseAdapter):
    """Base for platforms with direct API access."""
    platform_type = "api"


class BrowserAdapter(BaseAdapter):
    """Base for platforms requiring browser automation."""
    platform_type = "browser"

    @abstractmethod
    async def _login(self, page: "Page") -> None:
        """Perform browser-based login."""
        ...

    @abstractmethod
    async def _submit(self, page: "Page", content: "GeneratedContent") -> str:
        """Perform browser-based content submission. Returns post URL."""
        ...
```

Adapter registration uses a **registry dictionary** populated by:
1. Built-in adapters discovered via a manifest in `adapters/__init__.py`
2. Plugin adapters discovered via `entry_points` (see ADR-008)

### Consequences

**Positive**:
- Clean contract — every adapter guarantees the same 5 methods
- API vs Browser split allows shared Playwright infrastructure in BrowserAdapter
- New adapters only need to implement the abstract methods — framework handles orchestration
- Parallel publishing is trivial: `asyncio.gather(*[adapter.publish(content) for ...])`
- Culture profiles are decoupled from adapters — swappable independently
- Type checking catches missing method implementations at development time

**Negative**:
- Browser adapters are inherently more fragile than API adapters (DOM changes break them)
- The ABC interface may need extension if a platform requires a fundamentally different flow (e.g., multi-step publishing with approval)
- Two-level hierarchy (BaseAdapter -> APIAdapter/BrowserAdapter -> ConcreteAdapter) adds a layer of indirection

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **Duck typing (no ABC)** | No compile-time enforcement. Missing methods only discovered at runtime. Unacceptable for a tool publishing to 10 platforms. |
| **Protocol classes (structural typing)** | Technically valid but ABCs provide better error messages and explicit "this is the contract" documentation. Protocols are better for library boundaries, not internal architecture. |
| **Single adapter class with if/elif per platform** | Violates Open/Closed Principle. Adding a platform requires modifying core code. Untestable. |
| **Separate publish functions (no class)** | Loses ability to encapsulate authentication state, rate limiting, retry logic per adapter. |

---

## ADR-003: LLM Abstraction with Provider Pattern

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-020, FR-022, US-008, AC-009

### Context

Content generation is the core value proposition of Content Cannon. The system must support:
- **Claude API** (cloud) — highest quality content generation
- **Ollama** (local) — fully offline operation, no API costs

Users configure their preferred provider. The system must be extensible to support future LLM providers (OpenAI, Gemini, local GGUF models) without modifying content generation logic.

The LLM is used for:
1. Topic research and knowledge extraction
2. Platform-specific content generation (using culture profiles and templates)
3. Content refinement and adaptation

### Decision

Implement a **LLMProvider** abstract base class with concrete implementations for Claude and Ollama. Content generation logic calls the provider through a unified `generate()` method.

```python
from abc import ABC, abstractmethod
from typing import Optional

class LLMProvider(ABC):
    """Abstract LLM provider interface."""

    provider_name: str

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """Generate text from the LLM. Returns raw text response."""
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider is reachable and configured."""
        ...

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the model identifier being used."""
        ...


class ClaudeProvider(LLMProvider):
    provider_name = "claude"
    # Uses anthropic SDK, model configurable (default: claude-sonnet-4-20250514)


class OllamaProvider(LLMProvider):
    provider_name = "ollama"
    # Uses ollama SDK, model configurable (default: llama3.1:8b)
```

The provider is instantiated once during CLI startup based on config, injected into the content generation engine via dependency passing. Failover from Claude to Ollama is configurable but not automatic (explicit user choice).

### Consequences

**Positive**:
- Clean separation — content generation templates are LLM-agnostic
- Adding a new LLM provider requires only implementing 3 methods
- Testing is simple — mock the LLMProvider interface
- Ollama support enables fully offline operation
- Provider configuration is centralized in YAML config

**Negative**:
- Different LLMs produce different quality levels — culture profiles may need provider-specific prompt tuning
- Ollama's smaller models may not follow complex content templates as reliably as Claude
- No automatic failover means user must manually switch if their configured provider is unavailable

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **LangChain** | Massive dependency with abstractions we don't need (chains, agents, vector stores). Our use case is simple prompt-in, text-out. |
| **LiteLLM** | Lightweight but adds dependency for something achievable with 50 lines of provider code. Also phone-homes for telemetry. |
| **Direct SDK calls (no abstraction)** | Works for 2 providers but becomes messy when adding more. No testability without provider abstraction. |
| **Automatic failover chain** | Adds complexity and unpredictable behavior. If a user configures Claude, they expect Claude quality. Silent fallback to a smaller model would degrade content quality without visibility. |

---

## ADR-004: Playwright for Browser Automation Adapters

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-011, AC-004

### Context

Four platforms (Hacker News, Product Hunt, Lobsters, IndieHackers) have no public write API. Content submission requires interacting with their web forms via browser automation. Requirements:
- Login with cookies or username/password
- Navigate to submit forms
- Fill fields and submit
- Capture the resulting post URL
- Handle CAPTCHAs, rate limits, and form validation errors gracefully

### Decision

Use **Playwright** (via `playwright-async` Python bindings) for all browser automation adapters.

Key implementation patterns:
- **Persistent browser context**: Store session cookies in a local directory so users don't re-login every run
- **Headless by default**: Run in headless mode. `--headed` flag for debugging
- **Explicit waits**: Use Playwright's `wait_for_selector` and `wait_for_navigation` instead of arbitrary sleeps
- **Screenshot on failure**: Capture a screenshot when a submission fails for debugging
- **Single browser instance**: Share one Chromium browser instance across all browser adapters to reduce resource usage

```python
class BrowserAdapter(BaseAdapter):
    platform_type = "browser"
    _browser: Optional["Browser"] = None
    _context: Optional["BrowserContext"] = None

    async def _get_context(self) -> "BrowserContext":
        """Get or create a persistent browser context with saved cookies."""
        if self._context is None:
            from playwright.async_api import async_playwright
            pw = await async_playwright().start()
            self._browser = await pw.chromium.launch(headless=True)
            self._context = await self._browser.new_context(
                storage_state=self._get_cookie_path()
            )
        return self._context
```

### Consequences

**Positive**:
- Playwright supports Chromium, Firefox, and WebKit — widest compatibility
- Async-native API fits our asyncio architecture
- Auto-wait for elements reduces flakiness vs Selenium
- Persistent contexts avoid re-authentication on every run
- Screenshot-on-failure aids debugging of automation issues
- Playwright's codegen tool accelerates writing new browser adapters

**Negative**:
- Playwright requires ~200MB browser binaries (downloaded once)
- Browser automation is inherently fragile — DOM changes can break adapters
- Headless browser detection by platforms may block automation
- CAPTCHA handling is limited — may require manual intervention
- Increases test complexity — need mock browser contexts or integration test environments

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **Selenium** | Slower, no async support, requires separate driver management (chromedriver). Less reliable auto-waiting. |
| **Puppeteer (via pyppeteer)** | Python port is poorly maintained. Chromium-only. |
| **requests + BeautifulSoup (scraping)** | Cannot execute JavaScript. Many forms require JS for CSRF tokens, dynamic fields. |
| **Direct HTTP form submission** | Works for simple forms (HN) but fragile for JS-heavy sites (Product Hunt). Not generalizable across all 4 platforms. |

---

## ADR-005: Fernet Symmetric Encryption for Credential Storage

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-030, FR-031, FR-032, US-004, AC-005

### Context

Content Cannon stores API keys, OAuth tokens, and session cookies for up to 10 platforms. Requirements:
- Credentials encrypted at rest (never stored as plain text)
- Never appear in logs or terminal output
- Support environment variable override for CI/automation
- Single-user local tool — no multi-tenancy
- No cloud key management — everything local

### Decision

Use **Fernet symmetric encryption** from the `cryptography` library.

Architecture:
1. On first run (`content-cannon config init`), generate a random Fernet key
2. Store the key in `~/.content-cannon/master.key` with `0600` permissions (owner-only read/write)
3. All credentials encrypted with this key, stored in `~/.content-cannon/credentials.enc`
4. Credentials file is a Fernet-encrypted JSON blob
5. Environment variables (`CC_REDDIT_CLIENT_ID`, etc.) override stored credentials at runtime

```python
from cryptography.fernet import Fernet
import json, os

class CredentialStore:
    KEY_FILE = "~/.content-cannon/master.key"
    CRED_FILE = "~/.content-cannon/credentials.enc"

    def __init__(self):
        self.key_path = os.path.expanduser(self.KEY_FILE)
        self.cred_path = os.path.expanduser(self.CRED_FILE)

    def _get_fernet(self) -> Fernet:
        with open(self.key_path, "rb") as f:
            return Fernet(f.read())

    def load(self) -> dict:
        if not os.path.exists(self.cred_path):
            return {}
        fernet = self._get_fernet()
        with open(self.cred_path, "rb") as f:
            return json.loads(fernet.decrypt(f.read()))

    def save(self, credentials: dict) -> None:
        fernet = self._get_fernet()
        encrypted = fernet.encrypt(json.dumps(credentials).encode())
        with open(self.cred_path, "wb") as f:
            f.write(encrypted)
        os.chmod(self.cred_path, 0o600)
```

Environment variable naming convention: `CC_{PLATFORM}_{FIELD}` (e.g., `CC_REDDIT_CLIENT_ID`, `CC_TWITTER_API_KEY`). Environment variables take precedence over stored credentials.

### Consequences

**Positive**:
- Credentials encrypted at rest — not readable without the master key
- File permissions (0600) prevent other users on shared machines from reading
- Fernet is authenticated encryption (AES-128-CBC + HMAC) — tamper-evident
- Simple implementation — no key derivation, no password prompts
- Environment variable override enables CI/CD usage without touching encrypted store
- `cryptography` library is the de-facto standard for Python encryption

**Negative**:
- Master key stored as a file — if compromised, all credentials are exposed
- No password-based key derivation (no user master password) — relies on filesystem permissions
- No credential rotation or expiry tracking
- Cannot selectively decrypt individual credentials — entire store loaded into memory

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **OS keychain (keyring library)** | Cross-platform keychain support is inconsistent. Docker environments lack keychains. Adds OS-specific failure modes. |
| **GPG encryption** | Requires GPG setup, key management. Too much friction for a developer tool. |
| **Plain text with file permissions** | Insufficient — `0600` permissions are not encryption. Does not meet AC-005. |
| **HashiCorp Vault** | Cloud/server dependency. Contradicts "fully local" requirement. |
| **Password-derived key (PBKDF2 + Fernet)** | Better security but adds interactive password prompt on every command. Degrades DX for a single-user local tool. Could be added as an optional enhancement in V2. |

---

## ADR-006: YAML for Configuration, JSON for Campaign State

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-013, FR-040, FR-041, FR-042, US-009

### Context

Content Cannon has two categories of persistent data:
1. **Configuration**: Platform settings, LLM provider choice, defaults — edited by humans
2. **Campaign state**: Generated content, publish results, timestamps — written/read by the tool

These have different access patterns: configuration is hand-edited and version-controlled; campaign state is machine-generated and queried programmatically.

### Decision

- **YAML** for all human-edited configuration:
  - `~/.content-cannon/config.yaml` — main configuration
  - `culture_profiles/*.yaml` — platform culture profiles
  - `templates/*.yaml` — content generation templates
- **JSON** for all machine-generated state:
  - `~/.content-cannon/campaigns/*.json` — individual campaign records
  - `~/.content-cannon/credentials.enc` — encrypted JSON blob (see ADR-005)

All configuration models are validated with **Pydantic** on load. Invalid config produces clear error messages with the field path and expected type.

```yaml
# Example: ~/.content-cannon/config.yaml
llm:
  provider: claude          # or "ollama"
  model: claude-sonnet-4-20250514
  temperature: 0.7
  max_tokens: 4096

platforms:
  reddit:
    enabled: true
    subreddits: [programming, SideProject]
    post_type: text
  devto:
    enabled: true
    tags: [opensource, ai]
```

### Consequences

**Positive**:
- YAML is developer-friendly for hand-editing (comments supported, no trailing commas issues)
- JSON is fast to parse and reliable for machine-generated data
- Pydantic validation catches config errors early with actionable messages
- Campaign JSON files are individually loadable — no database required
- Culture profiles in YAML are readable and editable by non-developers

**Negative**:
- Two serialization formats to maintain (YAML + JSON)
- YAML parsing is slower than JSON (negligible for config-sized files)
- YAML's implicit typing can cause issues (e.g., `no` interpreted as `false`). Mitigated by Pydantic validation.
- No query capability on campaign JSON files — must load all to list/filter

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **TOML** | Valid for configuration but less common in the Python ecosystem for complex nested structures. Culture profiles would be awkward in TOML. |
| **JSON for everything** | No comment support. Painful to hand-edit. Trailing comma errors. |
| **SQLite** | Overkill for a CLI tool with <1000 campaigns. Adds database complexity and migration concerns. |
| **YAML for everything** | YAML serialization of machine-generated data (campaign results with URLs, timestamps) is error-prone. JSON is more predictable for structured data. |

---

## ADR-007: asyncio + aiohttp for Parallel Publishing

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-005, AC-010, NFR publish latency <30s

### Context

Content Cannon must publish to up to 10 platforms in parallel, with a target latency of under 30 seconds for all platforms combined (AC-010). Sequential publishing to 10 platforms would take 60-120 seconds (each publish involves HTTP requests, potential retries, and Playwright browser interactions).

Python 3.11+ has mature asyncio support. The question is whether to use threading, multiprocessing, or async I/O for parallelism.

### Decision

Use **asyncio** as the concurrency model with **httpx** (async) for HTTP requests.

Architecture:
- Each adapter's `publish()` method is an `async` function
- The publishing engine uses `asyncio.gather()` with `return_exceptions=True` to publish in parallel
- `asyncio.Semaphore` limits concurrent browser adapters (max 2 concurrent Playwright instances to limit memory)
- Per-platform rate limiting via `asyncio.sleep()` between requests

```python
async def publish_all(
    adapters: list[BaseAdapter],
    contents: dict[str, GeneratedContent],
    max_browser_concurrency: int = 2,
) -> list[PublishResult]:
    browser_semaphore = asyncio.Semaphore(max_browser_concurrency)

    async def publish_one(adapter: BaseAdapter, content: GeneratedContent):
        if adapter.platform_type == "browser":
            async with browser_semaphore:
                return await adapter.publish(content)
        return await adapter.publish(content)

    results = await asyncio.gather(
        *[publish_one(adapter, contents[adapter.platform_name])
          for adapter in adapters],
        return_exceptions=True,
    )
    return [
        r if isinstance(r, PublishResult)
        else PublishResult(success=False, error=str(r))
        for r in results
    ]
```

**httpx** is chosen over `aiohttp` because:
- httpx has a requests-compatible API (easier for developers)
- Supports both sync and async in the same library
- Better type annotations and modern Python idioms
- HTTP/2 support out of the box

### Consequences

**Positive**:
- All 10 platforms publish concurrently — 30-second target achievable
- Semaphore prevents resource exhaustion from too many browser instances
- `return_exceptions=True` ensures one platform failure doesn't abort others
- asyncio is stdlib — no additional concurrency framework needed
- httpx provides clean async HTTP client with timeout, retry, and connection pooling

**Negative**:
- Click commands are synchronous — requires `asyncio.run()` bridge at command level
- Debugging concurrent async code is harder than sequential
- PRAW (Reddit library) is synchronous — requires wrapping in `asyncio.to_thread()` or using async-praw
- Stack traces in async code can be less readable

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **Threading (concurrent.futures)** | GIL limits true parallelism. Thread safety concerns with shared browser state. More complex error handling. |
| **Multiprocessing** | Cannot share Playwright browser instances across processes. High memory overhead (separate Python interpreters). Serialization overhead for passing content objects. |
| **aiohttp** | Valid but API is less Pythonic than httpx. No sync mode for testing. |
| **Sequential publishing** | Would take 60-120 seconds. Violates AC-010 (30-second target). |

---

## ADR-008: Plugin System via Entry Points and Directory Scanning

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect
**Relates to**: FR-050, FR-051, US-007, AC-008

### Context

Content Cannon must support adding new platform adapters without modifying core code (FR-050). A developer should be able to add a new adapter in under 30 minutes (AC-008). The plugin system must support two use cases:
1. **Internal plugins**: Adapters bundled with the package (the 10 built-in platforms)
2. **External plugins**: Third-party adapters installed as separate packages

### Decision

Implement a **dual discovery mechanism**:

1. **Directory scanning** for built-in adapters:
   - All files in `src/content_cannon/adapters/api/` and `src/content_cannon/adapters/browser/` are auto-discovered
   - Each adapter module exports an `Adapter` class that subclasses `BaseAdapter`
   - Discovery is automatic — drop a file, it's registered

2. **Entry points** for external plugins:
   - External packages register adapters via `pyproject.toml` entry points
   - Entry point group: `content_cannon.adapters`
   - Example: `my_platform = my_package.adapters:MyPlatformAdapter`

```python
# Plugin loader
import importlib
import pkgutil
from importlib.metadata import entry_points

class AdapterRegistry:
    _adapters: dict[str, type["BaseAdapter"]] = {}

    @classmethod
    def discover_builtin(cls):
        """Scan adapters/api/ and adapters/browser/ directories."""
        for subpackage in ["api", "browser"]:
            package = importlib.import_module(
                f"content_cannon.adapters.{subpackage}"
            )
            for _, module_name, _ in pkgutil.iter_modules(package.__path__):
                module = importlib.import_module(
                    f"content_cannon.adapters.{subpackage}.{module_name}"
                )
                if hasattr(module, "Adapter"):
                    adapter_cls = module.Adapter
                    cls._adapters[adapter_cls.platform_name] = adapter_cls

    @classmethod
    def discover_plugins(cls):
        """Discover external plugins via entry_points."""
        eps = entry_points(group="content_cannon.adapters")
        for ep in eps:
            adapter_cls = ep.load()
            cls._adapters[adapter_cls.platform_name] = adapter_cls

    @classmethod
    def get(cls, platform_name: str) -> type["BaseAdapter"]:
        return cls._adapters[platform_name]

    @classmethod
    def all(cls) -> dict[str, type["BaseAdapter"]]:
        return dict(cls._adapters)
```

Plugin developers create an adapter by:
1. Creating a class that extends `APIAdapter` or `BrowserAdapter`
2. Implementing the required abstract methods
3. Adding a culture profile YAML
4. Registering via `entry_points` in their `pyproject.toml`

### Consequences

**Positive**:
- Zero-config for built-in adapters — directory scanning is automatic
- External plugins use standard Python packaging (pip-installable)
- Entry points are a well-established Python pattern (used by pytest, setuptools, etc.)
- New built-in adapters require only: new file + culture profile (no registration code)
- `content-cannon platforms list` can show all discovered adapters (built-in + plugins)

**Negative**:
- Entry point discovery requires the package to be installed (not just importable)
- No plugin versioning or compatibility checking in V1
- Directory scanning could accidentally load non-adapter modules (mitigated by requiring `Adapter` class export)
- No plugin sandboxing — malicious plugins have full system access

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **Entry points only** | Would require built-in adapters to also use entry points, adding unnecessary packaging complexity for internal code. |
| **stevedore (OpenStack plugin library)** | Heavy dependency for a simple use case. Entry points + directory scanning achieves the same result with no additional dependency. |
| **importlib with explicit manifest** | Requires maintaining a list of adapters. Forgetting to add a new adapter to the manifest is a common bug. |
| **Dynamic import from config** | Security risk — users specifying arbitrary Python modules to import. Also complicates the "just drop a file" developer experience. |

---

## ADR-009: Auto-Auth Wizard with Local OAuth Server

**Status**: Accepted
**Date**: 2026-03-04
**Deciders**: Solution Architect, CEO/CTO
**Relates to**: FR-030, FR-031, FR-032, US-004, AC-005

### Context

Getting API keys and OAuth tokens is the #1 friction point for a multi-platform tool. Each platform has a different auth flow:
- **OAuth2 platforms** (Reddit, Twitter/X, LinkedIn): Require app registration + OAuth authorization flow
- **API key platforms** (Dev.to, Hashnode): User copies a key from settings page
- **Token platforms** (Medium): Integration token from settings (legacy)
- **Session platforms** (HN, Product Hunt, Lobsters, IndieHackers): Username/password → session cookies

Manual setup across 10 platforms could take 30-60 minutes. This contradicts US-001 (promote in under 5 minutes).

### Decision

Implement a **three-tier auto-auth system**:

**Tier 1: Built-in OAuth Server (Reddit, Twitter/X, LinkedIn)**
```python
class OAuthWizard:
    """Starts a local HTTP server, opens browser, catches OAuth callback."""

    async def authorize(self, platform: str) -> Credentials:
        # 1. Start local server on localhost:9876
        # 2. Open browser to platform's OAuth authorize URL
        #    with redirect_uri=http://localhost:9876/callback
        # 3. User clicks "Authorize" in browser
        # 4. Platform redirects to our local server with auth code
        # 5. Exchange code for access token
        # 6. Encrypt and store token
        # 7. Kill local server
        return credentials
```
- Uses pre-registered OAuth app credentials bundled with Content Cannon
- User just clicks "Authorize" in their browser — zero copy-paste
- Tokens auto-refresh when expired

**Tier 2: Guided Browser Extraction (Dev.to, Hashnode, Medium)**
```python
class BrowserAuthWizard:
    """Opens Playwright browser, guides user to settings, extracts key."""

    async def extract_key(self, platform: str) -> Credentials:
        # 1. Open Playwright browser to platform's settings/API page
        # 2. Print instructions: "Generate an API key and it will be captured"
        # 3. Monitor page for key generation (MutationObserver or polling)
        # 4. Auto-capture the key from the DOM
        # 5. Encrypt and store
        return credentials
```
- Falls back to manual paste if auto-capture fails

**Tier 3: Session Login (HN, Product Hunt, Lobsters, IndieHackers)**
```python
class SessionAuthWizard:
    """Opens Playwright browser, user logs in, captures session cookies."""

    async def login(self, platform: str) -> Credentials:
        # 1. Open Playwright browser to platform's login page
        # 2. User logs in manually (we don't touch passwords)
        # 3. Capture session cookies after successful login
        # 4. Encrypt and store cookies
        # 5. Re-login automatically when cookies expire
        return credentials
```
- User types their own password in the real browser — we never see it
- We only capture the resulting session cookies

**CLI Experience:**
```bash
$ content-cannon auth add reddit
⧖ Starting OAuth flow for Reddit...
→ Opening browser to authorize Content Cannon...
→ Waiting for authorization callback...
✓ Reddit authorized! Token stored securely.

$ content-cannon auth add devto
⧖ Opening Dev.to settings page...
→ Click "Generate API Key" in the browser window
→ Watching for key generation...
✓ API key captured and stored securely.

$ content-cannon auth add hackernews
⧖ Opening Hacker News login page...
→ Log in with your credentials in the browser window
→ Waiting for successful login...
✓ Session captured and stored securely.

$ content-cannon auth add --all
⧖ Setting up all 10 platforms...
→ [1/10] Reddit: OAuth flow... ✓
→ [2/10] Dev.to: API key extraction... ✓
→ [3/10] Twitter/X: OAuth flow... ✓
...
✓ All platforms authenticated! (8/10 successful, 2 skipped)
```

### Consequences

**Positive**:
- Near-zero friction auth for OAuth platforms (one browser click)
- API key platforms need zero copy-paste when auto-capture works
- Session platforms never expose passwords to our code
- `auth add --all` batch onboarding in one flow
- Falls back gracefully to manual input at every tier

**Negative**:
- Pre-registered OAuth apps need maintenance (Reddit/Twitter/LinkedIn developer accounts)
- Browser auto-capture is fragile to DOM changes
- Local OAuth server requires an available port
- OAuth app credentials are bundled in source (mitigated: they're client-side, not secrets)

### Alternatives Considered

| Alternative | Reason for Rejection |
|---|---|
| **Manual-only (copy-paste keys)** | 30-60 min setup across 10 platforms. Unacceptable UX. |
| **Central auth proxy service** | Contradicts local-first principle. Would require cloud infrastructure. |
| **Fully headless automation** | Can't handle 2FA, CAPTCHAs, or password entry securely. |
| **Store passwords directly** | Security nightmare. Never store user passwords. Session cookies are sufficient. |
