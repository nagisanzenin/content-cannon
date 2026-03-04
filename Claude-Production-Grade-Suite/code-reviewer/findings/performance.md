# Performance Findings: Content Cannon

## Review Scope

Parallel publishing architecture, HTTP client management, browser concurrency, and content generation pipeline.

---

## P1: Content generation is sequential (MEDIUM)

**File**: `core/content_generator.py` (lines 261-299)

**Current Behavior**: `generate_all()` calls `generate_content()` in a sequential for-loop.

**Impact**: For 10 platforms with 5-15 seconds per LLM call, content generation takes 50-150 seconds total. This dominates the end-to-end time and makes the 30-second total target (AC-010) impossible.

**Recommendation**: Use `asyncio.gather()` to parallelize LLM calls. Both the Anthropic and Ollama clients support concurrent requests. Add rate limiting if needed:

```python
async def generate_all(self, topic, platforms, canonical_url=None):
    import asyncio
    semaphore = asyncio.Semaphore(5)  # Limit concurrent LLM calls

    async def _generate_one(name, config):
        async with semaphore:
            return name, await self.generate_content(topic, name, config, canonical_url)

    tasks = [_generate_one(name, config)
             for name, config in platforms.items() if config.enabled]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    contents = {}
    for result in results:
        if isinstance(result, tuple):
            name, content = result
            contents[name] = content
        # Handle exceptions...
    return contents
```

**Estimated Improvement**: 50-150s down to 10-30s (5x improvement).

---

## P2: asyncio.gather correctly used for parallel publishing (GOOD)

**File**: `core/publisher.py` (lines 104-110)

```python
if self.parallel:
    coroutines = [
        self.publish_one(adapter, content, browser_semaphore)
        for adapter, content in tasks
    ]
    raw_results = await asyncio.gather(*coroutines, return_exceptions=True)
```

**Verdict**: CORRECTLY IMPLEMENTED. Publishing is properly parallelized with:
- `asyncio.gather()` for concurrent execution
- `return_exceptions=True` to prevent one failure from aborting all
- Browser semaphore to limit concurrent Playwright instances
- Sequential fallback via `self.parallel` flag

---

## P3: HTTP clients created per-adapter, not shared (MEDIUM)

**Files**: `adapters/api/devto.py`, `linkedin.py`, `medium.py`, `hashnode.py`

**Current Behavior**: Each adapter creates its own `httpx.AsyncClient` with a 30-second timeout. These clients are never closed.

**Impact**:
- Each client maintains its own connection pool (default: 100 connections per host)
- 6 API adapters = 6 independent connection pools
- Clients are not closed after publish, causing connection pool leaks

**Recommendation**:
1. Close clients after publish (add `_cleanup()` to APIAdapter)
2. For V2, consider a shared HTTP client pool passed via dependency injection

---

## P4: Twitter adapter creates new client per request (HIGH)

**File**: `adapters/api/twitter.py` (lines 115, 145)

**Current Behavior**: Every `_post_tweet()` call creates a new `httpx.AsyncClient`. For a thread of N tweets, this creates N clients.

**Impact**: Twitter threads can be 10+ tweets. Each creates a new TCP connection with TLS handshake. This adds ~100-200ms per tweet and increases the chance of rate limiting.

**Recommendation**: Create a persistent `self._client` in `authenticate()`, matching the pattern of other adapters.

---

## P5: Browser concurrency properly limited by semaphore (GOOD)

**File**: `core/publisher.py` (line 92)

```python
browser_semaphore = asyncio.Semaphore(self.max_browser_concurrency)
```

**Config**: Default is 2 (configurable via `config.publishing.max_browser_concurrency`, max 4).

**Verdict**: CORRECTLY IMPLEMENTED. Browser adapters require significant memory (~200MB per Chromium instance). The semaphore appropriately limits concurrency.

---

## P6: No Playwright browser instance sharing across adapters (MEDIUM)

**File**: `adapters/base.py` (lines 88-101)

**Current Behavior**: Each BrowserAdapter creates its own `async_playwright()` instance, launches its own Chromium browser, and creates its own context. With the semaphore limiting to 2 concurrent browser adapters, this means 2 separate Chromium processes.

**ADR Drift**: ADR-004 specifies "Single browser instance: Share one Chromium browser instance across all browser adapters to reduce resource usage."

**Impact**: 2 Chromium processes use ~400MB vs ~200MB for a shared instance with 2 contexts.

**Recommendation**: Create a shared `PlaywrightManager` that launches one browser and distributes contexts to adapters.

---

## P7: Culture profile caching works correctly (GOOD)

**File**: `core/content_generator.py` (line 29)

```python
self._culture_cache: dict[str, CultureProfile] = {}
```

Profiles are loaded from YAML once and cached for the session. This avoids redundant filesystem reads and YAML parsing.

---

## P8: Credential store loaded once and cached (GOOD)

**File**: `auth/resolver.py` (lines 48-52)

```python
def _get_store(self) -> CredentialStore:
    if self._cache is None:
        self._cache = self.store.load()
    return self._cache
```

The encrypted credential store is decrypted once and cached. This avoids repeated decryption for multi-platform operations.

---

## P9: Campaign JSON files not indexed (LOW)

**File**: `campaigns/manager.py` (lines 64-103)

`list_campaigns()` reads and deserializes every JSON file in the campaigns directory, sorted by mtime. For a user with 100+ campaigns, this could take noticeable time.

**Impact**: LOW for V1 (most users will have <50 campaigns). For V2, consider an index file or SQLite.

---

## Performance Scorecard

| Area | Status | Score |
|------|--------|-------|
| Parallel publishing | Well-implemented | 9/10 |
| Browser concurrency | Properly limited | 8/10 |
| HTTP client management | Needs cleanup | 5/10 |
| Content generation | Bottleneck (sequential) | 3/10 |
| Caching (profiles, creds) | Good | 8/10 |
| Campaign storage | Adequate for V1 | 7/10 |

**Overall Performance Score: 6.7/10**

**Top 3 Performance Improvements (by impact):**
1. Parallelize content generation (P1) -- 5x improvement on generation time
2. Fix Twitter client-per-request (P4) -- reduces thread publishing time
3. Share Playwright browser instance (P6) -- reduces memory by ~200MB
