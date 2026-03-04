# Tech Stack — Content Cannon

## Pinned Dependencies

All versions pinned to ensure reproducible builds. Minimum Python version: **3.11**.

---

## Core Runtime

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **python** | >=3.11,<3.14 | Runtime | Required for `asyncio.TaskGroup`, `tomllib`, `StrEnum` |

## CLI & Terminal UI

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **click** | ~=8.1.7 | CLI framework | Command groups, arguments, options, help generation |
| **rich** | ~=13.9.4 | Terminal UI | Tables, panels, progress bars, Markdown rendering, syntax highlighting |
| **rich-click** | ~=1.8.4 | Rich + Click integration | Styled `--help` output, command group formatting |

## HTTP & API Clients

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **httpx** | ~=0.27.2 | Async HTTP client | Used for Dev.to, LinkedIn, Twitter, Hashnode, Medium APIs |
| **praw** | ~=7.8.1 | Reddit API wrapper | Synchronous — wrapped with `asyncio.to_thread()` |
| **gql** | ~=3.5.0 | GraphQL client | Used for Hashnode GraphQL API |
| **gql[httpx]** | ~=3.5.0 | GraphQL transport | httpx transport for async GraphQL |

## Browser Automation

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **playwright** | ~=1.49.1 | Browser automation | Chromium for HN, Product Hunt, Lobsters, IndieHackers |

## LLM Integration

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **anthropic** | ~=0.39.0 | Claude API SDK | Content generation (cloud provider) |
| **ollama** | ~=0.4.4 | Ollama SDK | Content generation (local provider) |

## Security & Encryption

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **cryptography** | ~=43.0.3 | Fernet encryption | Credential encryption at rest |

## Configuration & Validation

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **pydantic** | ~=2.10.3 | Data validation | Config validation, data models, serialization |
| **pydantic-settings** | ~=2.7.0 | Settings management | Environment variable loading for credentials |
| **pyyaml** | ~=6.0.2 | YAML parsing | Config files, culture profiles, templates |

## Testing

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **pytest** | ~=8.3.4 | Test framework | Unit and integration tests |
| **pytest-asyncio** | ~=0.24.0 | Async test support | Testing async adapter methods |
| **pytest-cov** | ~=6.0.0 | Coverage reporting | Minimum 80% coverage target |
| **respx** | ~=0.21.1 | HTTP mocking | Mock httpx requests in tests |
| **pytest-mock** | ~=3.14.0 | Mock utilities | General mocking support |
| **pytest-playwright** | ~=0.5.2 | Playwright test support | Browser adapter testing |

## Development & Quality

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **ruff** | ~=0.8.3 | Linter + formatter | Replaces flake8, isort, black |
| **mypy** | ~=1.13.0 | Type checking | Static type analysis |
| **pre-commit** | ~=4.0.1 | Git hooks | Run ruff + mypy on commit |

## Build & Distribution

| Package | Version | Purpose | Notes |
|---|---|---|---|
| **hatchling** | ~=1.25.0 | Build backend | Modern Python build system |
| **hatch** | ~=1.13.0 | Project manager | Build, test, version management |

---

## Docker Base Image

```dockerfile
FROM python:3.12-slim-bookworm
```

- **Why 3.12**: Latest stable Python with performance improvements
- **Why slim-bookworm**: Minimal Debian base, sufficient for Playwright browser dependencies
- Playwright browsers installed inside container via `playwright install --with-deps chromium`

---

## Version Pinning Strategy

- **Tilde (`~=`)**: Allow patch updates only (e.g., `~=8.1.7` allows `8.1.8` but not `8.2.0`)
- **Lock file**: `requirements-lock.txt` generated from `pip-compile` for exact reproducibility
- **Minimum versions**: Tested against the pinned minimum; CI also tests against latest

---

## Dependency Tree (Key Relationships)

```
content-cannon
├── click (CLI)
│   └── rich-click (styled help)
│       └── rich (terminal rendering)
├── httpx (async HTTP)
│   └── httpcore, h2, anyio
├── praw (Reddit)
│   └── prawcore, websocket-client
├── gql[httpx] (GraphQL)
│   └── graphql-core
├── playwright (browser automation)
│   └── pyee, greenlet
├── anthropic (Claude LLM)
│   └── httpx, pydantic, tokenizers
├── ollama (local LLM)
│   └── httpx, pydantic
├── cryptography (encryption)
│   └── cffi
├── pydantic (validation)
│   └── pydantic-core, annotated-types
├── pydantic-settings (env vars)
│   └── pydantic, python-dotenv
└── pyyaml (YAML config)
```

---

## System Requirements

| Requirement | Minimum | Recommended |
|---|---|---|
| Python | 3.11 | 3.12 |
| OS | macOS 12+, Ubuntu 22.04+, Windows 10+ | macOS 14+, Ubuntu 24.04 |
| RAM | 2 GB | 4 GB (Playwright browsers use memory) |
| Disk | 500 MB (including Playwright browsers) | 1 GB |
| Network | Required for API adapters and Claude LLM | Ollama for offline content generation |
| Docker (optional) | Docker Engine 24+ | Docker Desktop latest |
