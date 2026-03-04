# Remediation Plan: Content Cannon

## Auto-Fixed Issues (Applied to Implementation Code)

### FIX-01: Set 0700 permissions on config directory (MEDIUM - CR-01, OWASP-21)

**File**: `src/content_cannon/auth/store.py` -- `ensure_directories()`

**Problem**: Config directory created with default umask permissions (potentially 0755).

**Fix**: Set directory permissions to 0700 (owner only) after creation.

### FIX-02: Atomic file creation with correct permissions (MEDIUM - CR-06)

**File**: `src/content_cannon/auth/store.py` -- `save()` and `generate_key()`

**Problem**: File permissions set after write, creating a brief window of exposure.

**Fix**: Use `os.open()` with `O_CREAT | O_WRONLY` to create files with correct permissions atomically.

### FIX-03: Set permissions on browser state files (HIGH - CR-22, OWASP-11)

**File**: `src/content_cannon/auth/browser_auth.py` -- `login_and_capture_session()`

**Problem**: Browser state files saved by Playwright have default umask permissions.

**Fix**: Set 0600 permissions on browser state files after Playwright writes them.

### FIX-04: Sanitize API error messages to prevent token leakage (HIGH - CR-13, OWASP-03/04)

**Files**: All API adapters (`devto.py`, `linkedin.py`, `medium.py`, `hashnode.py`, `twitter.py`)

**Problem**: Raw API response text stored in error messages may contain reflected tokens.

**Fix**: Add a `_sanitize_error()` helper that truncates response text and redacts common token patterns.

### FIX-05: Generate and verify OAuth state parameter (MEDIUM - CR-17, OWASP-15)

**File**: `src/content_cannon/auth/oauth_server.py`

**Problem**: OAuth state parameter not generated or verified, allowing CSRF.

**Fix**: Generate a random state value, pass it with the auth URL, verify it on callback.

### FIX-06: Add basic prompt injection boundary markers (MEDIUM - OWASP-01)

**File**: `src/content_cannon/llm/prompts.py`

**Problem**: User topic input directly embedded in LLM prompt without sanitization.

**Fix**: Add explicit boundary markers and instruction to ignore any embedded directives.

### FIX-07: Fix ProductHunt validate_credentials always returning True (LOW - OWASP-20)

**File**: `src/content_cannon/adapters/browser/producthunt.py`

**Problem**: `validate_credentials()` returns True even if login fails.

**Fix**: Check for actual login success indicators before returning True.

### FIX-08: Clean up redundant serialization code (LOW - CR-07)

**File**: `src/content_cannon/models/credentials.py`

**Problem**: `to_serializable_dict()` has redundant code building dicts twice.

**Fix**: Remove the redundant first pass.

---

## HARDEN Agent Fixes (Applied by Production Pipeline)

### FIX-09: Enhanced error sanitization with comprehensive redaction (HIGH - OWASP-03/04, I-1)

**Files**: `src/content_cannon/adapters/base.py`, all API adapters

**Problem**: The original `_sanitize_error()` used a single regex pattern. Several token formats could evade redaction: Bearer tokens, URL-embedded API keys, OAuth parameters. Exception handler paths in all adapters exposed raw error strings without sanitization.

**Fix**:
- Replaced single `_SENSITIVE_PATTERNS` regex with a list of 5 targeted patterns covering: Bearer tokens, Authorization headers, key=value credentials, URL query parameter tokens, and OAuth parameter values.
- Applied `_sanitize_error()` to all exception handler paths in `devto.py`, `linkedin.py`, `medium.py`, `hashnode.py`, and `twitter.py` (previously only HTTP response errors were sanitized, not exception messages).
- Applied sanitization to GraphQL error messages in `hashnode.py`.
- Applied sanitization to Twitter's `_post_tweet` error path and `publish` exception handler.

### FIX-10: Encrypt browser state files at rest using Fernet (HIGH - OWASP-11/17, I-3, S-4)

**Files**: `src/content_cannon/adapters/base.py`, all browser adapters (`hackernews.py`, `indiehackers.py`, `lobsters.py`, `producthunt.py`)

**Problem**: Playwright `storage_state()` saves session cookies as plain JSON. These files could be read by any local process to hijack browser sessions.

**Fix**:
- Added `_get_fernet()`, `_decrypt_state_file()`, `_encrypt_state_file()`, and `_save_encrypted_state()` methods to `BrowserAdapter`.
- State files are now encrypted using the same Fernet master key from the credential store.
- On load, the adapter first attempts Fernet decryption; if that fails, it falls back to plain JSON (backwards-compatible migration path for pre-existing state files).
- Encrypted state files are written with 0600 permissions using atomic `os.open()`.
- Temporary decrypted files are cleaned up after use.
- All browser adapters updated to use `_save_encrypted_state()` instead of direct `context.storage_state()`.

### FIX-11: Remove plaintext password storage from browser adapters (HIGH - I-7)

**Files**: `src/content_cannon/adapters/browser/hackernews.py`, `indiehackers.py`, `lobsters.py`, `producthunt.py`

**Problem**: Browser adapters stored `self._password` as a plain string attribute on the adapter instance. If the adapter object was ever inspected (debugger, traceback, repr), the plaintext password would be visible.

**Fix**:
- Replaced `self._password` with `self._credentials` (the full credentials dict reference).
- Added `_get_password()` method that retrieves the password from the credentials dict only when needed for login operations.
- Password is never stored as a standalone string attribute on the adapter.

### FIX-12: Add `close()` method to API adapters for resource cleanup (HIGH - CQ-01)

**Files**: `src/content_cannon/adapters/base.py`, `src/content_cannon/core/publisher.py`

**Problem**: `httpx.AsyncClient` instances created in `authenticate()` were never explicitly closed, causing `ResourceWarning` and connection pool leaks.

**Fix**:
- Added `async close()` method to `APIAdapter` that calls `await self._client.aclose()`.
- Added `async close()` method to `BrowserAdapter` that delegates to `_cleanup()`.
- Updated `Publisher.publish_all()` to call `_close_adapters()` in a `finally` block after all publishing completes, ensuring resources are always released.

### FIX-13: Refactor Twitter adapter to use persistent httpx client (HIGH - CQ-02)

**File**: `src/content_cannon/adapters/api/twitter.py`

**Problem**: Twitter adapter created a new `httpx.AsyncClient` via `async with` for every API call. A thread of 10 tweets created 10 separate HTTP connections.

**Fix**:
- Created persistent `self._client = httpx.AsyncClient(timeout=15.0)` in `authenticate()`.
- Updated `validate_credentials()` and `_post_tweet()` to use the persistent client.
- Client is closed via the base `APIAdapter.close()` method called by the Publisher.

### FIX-14: Store and stop Playwright process manager in cleanup (HIGH - CQ-03)

**File**: `src/content_cannon/adapters/base.py`

**Problem**: `_get_context()` called `async_playwright().start()` but the returned process manager (`pw`) reference was lost. `_cleanup()` closed the browser and context but never stopped the Playwright subprocess, causing a process leak.

**Fix**:
- Added `_pw: Any = None` class attribute to `BrowserAdapter`.
- `_get_context()` now stores the Playwright manager as `self._pw`.
- `_cleanup()` now calls `await self._pw.stop()` after closing browser and context.

### FIX-15: Use proper slugify for campaign file naming (MEDIUM - CQ-08)

**File**: `src/content_cannon/models/campaign.py`

**Problem**: `get_file_name()` only replaced spaces with hyphens: `name.lower().replace(" ", "-")[:30]`. Special characters like `/`, `\`, `..`, null bytes from LLM-generated topic names could cause path traversal or filesystem issues.

**Fix**:
- Replaced manual sanitization with `slugify()` from `python-slugify` (already in deps).
- `slugify(name, max_length=30)` properly handles unicode, special characters, path separators, and produces safe `[a-z0-9-]` output.
- Falls back to `"untitled"` if slugify produces empty string.

### FIX-16: Fix pre-existing test mock path bug (LOW)

**File**: `tests/unit/test_engine.py`

**Problem**: `TestPublishContent.test_publish_content_with_mock_adapters` patched `content_cannon.core.engine.AdapterRegistry` but the import is a local import inside the function from `content_cannon.adapters.registry`.

**Fix**: Changed patch target to `content_cannon.adapters.registry.AdapterRegistry`.

---

## Documented Issues (Not Auto-Fixed)

### DOC-01: Master key not password-protected (MEDIUM - CR-02, S-1)

**Recommendation for V2**: Add optional PBKDF2-based key derivation. When enabled, user sets a master password that derives the encryption key. Store a salt alongside the key file.

```python
# Proposed V2 enhancement
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
import base64, os

def derive_key_from_password(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))
```

### DOC-03: Plugin system has no sandboxing (HIGH - E-1, S-2)

**Current state**: External plugins run with full process permissions.

**Recommendation for V2**: Document the trust model clearly in plugin documentation. Consider running plugins in a subprocess with limited permissions.

### DOC-04: No credential change audit log (MEDIUM - R-2)

**Recommendation for V2**: Write a simple append-only log file at `~/.content-cannon/audit.log` recording credential add/remove/verify events with timestamps. Do not log credential values.

### DOC-05: Ollama uses plain HTTP (LOW - T-5)

**Current state**: Ollama server defaults to `http://localhost:11434`.

**Recommendation**: Document that Ollama should only be accessed over localhost. If remote Ollama is used, HTTPS should be configured.

---

## Priority Matrix

| Priority | Fix ID | Description | Status |
|----------|--------|-------------|--------|
| P0 (Critical) | FIX-04 | Sanitize API error messages | FIXED |
| P0 (Critical) | FIX-09 | Enhanced error sanitization with comprehensive patterns | FIXED |
| P1 (High) | FIX-10 | Encrypt browser state files at rest | FIXED |
| P1 (High) | FIX-11 | Remove plaintext password storage from browser adapters | FIXED |
| P1 (High) | FIX-12 | Add close() method to API adapters | FIXED |
| P1 (High) | FIX-13 | Refactor Twitter adapter to persistent client | FIXED |
| P1 (High) | FIX-14 | Store and stop Playwright process manager | FIXED |
| P1 (High) | FIX-03 | Browser state file permissions | FIXED |
| P1 (High) | FIX-01 | Config directory permissions | FIXED |
| P1 (High) | FIX-02 | Atomic file creation | FIXED |
| P2 (Medium) | FIX-15 | Campaign file naming with proper slugify | FIXED |
| P2 (Medium) | FIX-05 | OAuth state verification | FIXED |
| P2 (Medium) | FIX-06 | Prompt injection mitigation | FIXED |
| P2 (Medium) | DOC-01 | Password-derived master key | DOCUMENTED |
| P2 (Medium) | DOC-03 | Plugin sandboxing | DOCUMENTED |
| P3 (Low) | FIX-16 | Fix test mock path bug | FIXED |
| P3 (Low) | FIX-07 | PH validate_credentials fix | FIXED |
| P3 (Low) | FIX-08 | Redundant serialization cleanup | FIXED |
| P3 (Low) | DOC-04 | Audit logging | DOCUMENTED |
| P3 (Low) | DOC-05 | Ollama HTTPS documentation | DOCUMENTED |
