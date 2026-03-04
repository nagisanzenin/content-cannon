# Code Quality Findings: Content Cannon

## Review Scope

All Python source files in `src/content_cannon/` (54 files, ~3,500 lines).

---

## Critical Issues (Must Fix)

None found after auto-fixes applied. See security-engineer outputs for critical security issues that were auto-fixed.

---

## High Severity Issues

### CQ-01: httpx.AsyncClient never explicitly closed in API adapters

**Files**: `adapters/api/devto.py`, `adapters/api/linkedin.py`, `adapters/api/medium.py`, `adapters/api/hashnode.py`

**Problem**: Each adapter creates an `httpx.AsyncClient` in `authenticate()` and stores it as `self._client`. These clients are never explicitly closed via `await self._client.aclose()`. While the GC will eventually close them, this can cause `ResourceWarning` and connection pool leaks under high concurrency.

**Example** (`devto.py` line 29):
```python
async def authenticate(self, credentials: dict[str, Any]) -> None:
    self._api_key = credentials["api_key"]
    self._client = httpx.AsyncClient(...)  # Never closed!
```

**Recommendation**: Add a `close()` or `__aenter__`/`__aexit__` method to APIAdapter, or close clients in a finally block after publish completes. The Publisher should call cleanup on adapters after publish_all.

**Severity**: HIGH
**Impact**: Resource leak under parallel publishing

---

### CQ-02: Twitter adapter creates new httpx.AsyncClient per request

**File**: `adapters/api/twitter.py` (lines 115, 145)

**Problem**: Unlike other API adapters that create a persistent `self._client`, the Twitter adapter creates a new `httpx.AsyncClient` via `async with` for every API call (`validate_credentials`, `_post_tweet`). For a thread of 10 tweets, this creates 10 separate HTTP connections instead of reusing one.

```python
async with httpx.AsyncClient(timeout=15.0) as client:
    response = await client.get(...)  # New connection each time
```

**Recommendation**: Create a persistent `self._client` in `authenticate()` like other adapters.

**Severity**: HIGH
**Impact**: Unnecessary connection overhead, potential rate limiting

---

### CQ-03: Playwright browser context not properly cleaned up on all error paths

**File**: `adapters/base.py` (line 88-101), all browser adapters

**Problem**: `BrowserAdapter._get_context()` starts a Playwright instance via `async_playwright().start()` but stores the Playwright manager object nowhere. If `_cleanup()` is called, it closes the browser and context but does NOT stop the Playwright process manager, causing a subprocess leak.

```python
pw = await async_playwright().start()  # <-- `pw` reference lost
self._browser = await pw.chromium.launch(...)
```

**Recommendation**: Store `pw` on `self._pw` and call `await self._pw.stop()` in `_cleanup()`.

**Severity**: HIGH
**Impact**: Playwright subprocess leak on every browser adapter usage

---

## Medium Severity Issues

### CQ-04: Content generation is sequential, not parallel

**File**: `core/content_generator.py` (lines 261-299)

**Problem**: `generate_all()` generates content for each platform sequentially in a for loop. With 10 platforms, this means 10 sequential LLM calls. Each call can take 5-15 seconds, resulting in 50-150 seconds total.

```python
async def generate_all(self, ...) -> dict[str, GeneratedContent]:
    contents = {}
    for platform_name, config in platforms.items():
        content = await self.generate_content(...)  # Sequential!
        contents[platform_name] = content
    return contents
```

**Recommendation**: Use `asyncio.gather()` to parallelize LLM calls:
```python
tasks = [self.generate_content(topic, name, config, url)
         for name, config in platforms.items() if config.enabled]
results = await asyncio.gather(*tasks, return_exceptions=True)
```

Note: Check LLM provider rate limits before enabling full parallelism.

**Severity**: MEDIUM
**Impact**: Content generation for 10 platforms takes 10x longer than necessary

---

### CQ-05: Missing type annotations on _get_context and _get_client

**Files**:
- `adapters/base.py` line 78: `_get_context` returns `Any` (has `# type: ignore[no-untyped-def]`)
- `llm/claude_provider.py` line 24: `_get_client` returns `Any`
- `llm/ollama_provider.py` line 23: `_get_client` returns `Any`

**Problem**: These methods lack return type annotations, which weakens type checking for all code that uses them.

**Severity**: MEDIUM
**Impact**: Reduced type safety, mypy cannot verify usage

---

### CQ-06: DRY violation -- browser adapter login code duplicated

**Files**: All 4 browser adapters (`hackernews.py`, `producthunt.py`, `lobsters.py`, `indiehackers.py`)

**Problem**: Each browser adapter contains nearly identical login logic:
1. Navigate to login page
2. Fill email/username field
3. Fill password field
4. Click submit
5. Wait for navigation
6. Check for logged-in indicator
7. Save state

This should be extracted into `BrowserAdapter` base class as a `_login()` template method with platform-specific selectors configured via class attributes.

**Severity**: MEDIUM
**Impact**: 4x code duplication, maintenance burden

---

### CQ-07: Exception handling swallows errors silently

**Files**: Multiple locations

| File | Line | Issue |
|------|------|-------|
| `adapters/registry.py` | 48 | `except Exception: continue` -- failed adapter imports silently ignored |
| `adapters/registry.py` | 63 | `except Exception: continue` -- failed plugin loads silently ignored |
| `core/content_generator.py` | 84 | Culture profile load failure returns default without logging |
| `llm/claude_provider.py` | 110 | `is_available()` catches all exceptions and returns False |
| `plugins/loader.py` | 36-37 | `except Exception: pass` -- all plugin discovery errors swallowed |

**Recommendation**: At minimum, log a warning when errors are swallowed. Consider adding a `--verbose` mode that surfaces these.

**Severity**: MEDIUM
**Impact**: Debugging difficulties, silent failures

---

### CQ-08: Campaign file naming uses topic name without proper sanitization

**File**: `models/campaign.py` (line 117)

```python
def get_file_name(self) -> str:
    safe_name = self.topic_knowledge.name.lower().replace(" ", "-")[:30]
    return f"{date_str}_{safe_name}_{self.campaign_id}.json"
```

**Problem**: Only replaces spaces with hyphens. Special characters like `/`, `\`, `..`, null bytes, etc. could cause path traversal or file creation issues. The topic name comes from LLM output and could contain any characters.

**Recommendation**: Use a proper slugify function or restrict to `[a-z0-9-]`.

**Severity**: MEDIUM
**Impact**: Potential file system issues with exotic topic names

---

## Low Severity Issues

### CQ-09: Duplicate import in cli/fire.py

**File**: `cli/fire.py` (lines 174-175, 220-222)

```python
# First occurrence (line 174)
from content_cannon.models.campaign import Campaign, CampaignStatus
import hashlib, time

# Second occurrence (line 220)
from content_cannon.models.campaign import Campaign, CampaignStatus
import hashlib, time
from datetime import datetime, timezone
```

**Problem**: Same imports appear in two branches of the `_fire_async` function. Should be at function top.

**Severity**: LOW
**Impact**: Code readability

---

### CQ-10: Unused import in cli/fire.py

**File**: `cli/fire.py` (line 8)

```python
from rich.progress import Progress, SpinnerColumn, TextColumn
```

`Progress`, `SpinnerColumn`, and `TextColumn` are imported but never used.

**Severity**: LOW
**Impact**: Dead code

---

### CQ-11: Magic numbers

| File | Line | Value | Description |
|------|------|-------|-------------|
| `llm/prompts.py` | various | 280 | Twitter char limit (should be constant) |
| `core/content_generator.py` | 212 | 280 | Twitter max len |
| `adapters/api/twitter.py` | 195 | 280 | Tweet truncation |
| `core/topic_parser.py` | 85, 87 | 8000 | Input truncation limit |

**Recommendation**: Extract to named constants in `constants.py`.

**Severity**: LOW
**Impact**: Maintenance, discoverability

---

### CQ-12: Pydantic model_post_init uses mutable default bypass

**File**: `models/content.py` (line 72)

```python
def model_post_init(self, __context: Any) -> None:
    """Calculate char_count after initialization."""
    self.char_count = total
```

This mutates the model after validation. While Pydantic supports this, it means `char_count` is always recalculated even if explicitly set. Consider using a computed_field instead (like Campaign model does).

**Severity**: LOW
**Impact**: Minor inconsistency

---

### CQ-13: No __all__ exports in package __init__.py files

**Files**: All `__init__.py` files

Most `__init__.py` files are either empty or minimal. No `__all__` declarations exist, which means `from content_cannon.auth import *` would import everything.

**Severity**: LOW
**Impact**: Public API surface unclear

---

## Summary

| Severity | Count | Auto-Fixed |
|----------|-------|------------|
| Critical | 0 | - |
| High | 3 | 0 (documented for dev team) |
| Medium | 5 | 0 (documented for dev team) |
| Low | 5 | 0 (documented for dev team) |
| **Total** | **13** | **0** |

Note: High severity code quality issues (CQ-01, CQ-02, CQ-03) require design decisions from the development team regarding adapter lifecycle management and are documented rather than auto-fixed.
