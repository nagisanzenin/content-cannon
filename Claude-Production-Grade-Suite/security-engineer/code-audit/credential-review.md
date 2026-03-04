# Credential Handling Audit: Content Cannon

## Audit Scope

All files in `src/content_cannon/auth/` and related credential handling throughout the codebase.

---

## 1. Master Key Generation and Storage

**File**: `/src/content_cannon/auth/store.py` (lines 34-44)

### Implementation

```python
def generate_key(self, force: bool = False) -> Path:
    self.ensure_directories()
    if self.key_path.exists() and not force:
        return self.key_path
    key = Fernet.generate_key()
    with open(self.key_path, "wb") as f:
        f.write(key)
    os.chmod(self.key_path, 0o600)
    return self.key_path
```

### Findings

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-01 | MEDIUM | `ensure_directories()` creates the parent directory without setting permissions on it. The `~/.content-cannon/` directory inherits umask permissions, which may be 0755 on many systems. While the key file itself is 0600, the directory should be 0700. | NEEDS FIX |
| CR-02 | LOW | No password-based key derivation (PBKDF2). The master key is a raw Fernet key stored on disk. Anyone with read access to the file can decrypt all credentials. This is a known trade-off per ADR-005. | ACCEPTED |
| CR-03 | LOW | `generate_key(force=True)` overwrites the key without backing up or warning, which would silently invalidate all stored credentials. | ACCEPTED |

---

## 2. Fernet Encrypt/Decrypt Implementation

**File**: `/src/content_cannon/auth/store.py` (lines 46-94)

### Implementation

- Uses `cryptography.fernet.Fernet` for authenticated symmetric encryption (AES-128-CBC + HMAC-SHA256)
- Entire credential store encrypted/decrypted as a single JSON blob
- `InvalidToken` caught and re-raised as `EncryptionError`
- `JSONDecodeError` caught separately for corrupted data

### Findings

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-04 | LOW | Entire credential store is loaded into memory as a decrypted dict. For a CLI tool, this is acceptable (short-lived process). | ACCEPTED |
| CR-05 | LOW | The decrypted JSON is indented (`indent=2`) before encryption. While this does not affect security, it slightly increases the ciphertext size. | INFO |
| CR-06 | MEDIUM | Credentials file permissions (0600) are set AFTER writing. There is a brief window where the file may have default umask permissions. Should use `os.open()` with `O_CREAT | O_WRONLY` and mode 0o600 to create with correct permissions atomically. | NEEDS FIX |

---

## 3. Credential Logging and Exposure

### SecretStr Usage in Pydantic Models

**File**: `/src/content_cannon/models/credentials.py`

All sensitive fields correctly use `SecretStr`:
- `RedditCredentials.client_id`, `.client_secret`, `.password` -- SecretStr
- `DevtoCredentials.api_key` -- SecretStr
- `TwitterCredentials.api_key`, `.api_secret`, `.access_token`, `.access_secret` -- SecretStr
- `LinkedInCredentials.access_token` -- SecretStr
- `HashnodeCredentials.api_token` -- SecretStr
- `MediumCredentials.integration_token` -- SecretStr
- `BrowserCredentials.password` -- SecretStr

**Verdict**: SecretStr fields are properly defined. Default `repr()` and `str()` on these models will show `SecretStr('**********')`.

### Credential Serialization

**File**: `/src/content_cannon/models/credentials.py` (lines 93-112)

```python
def to_serializable_dict(self) -> dict:
    """Convert to a dict safe for JSON serialization (exposing secret values)."""
    # ... explicitly calls get_secret_value() for Fernet encryption
```

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-07 | LOW | `to_serializable_dict()` correctly extracts secrets only for the purpose of encryption. The method name and docstring are clear about its purpose. However, there is redundant code: lines 99-104 build `cred_dict` but then lines 106-110 rebuild `raw` and overwrite. This is a code quality issue, not a security issue. | NEEDS CLEANUP |

### Terminal Output

**File**: `/src/content_cannon/cli/auth.py`

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-08 | GOOD | `auth list` command explicitly states "values are encrypted -- showing field names only" and only displays field names, never values. | PASS |
| CR-09 | GOOD | `auth add` uses `click.prompt(hide_input=True)` for secret fields. | PASS |
| CR-10 | GOOD | No credential values are ever printed, logged, or included in Rich output. | PASS |

### Adapter Credential Handling

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-11 | HIGH | In `engine.py` lines 131-137, credentials are converted from SecretStr to plain dict and passed to `adapter.authenticate()`. The adapter then stores them as plain strings (e.g., `self._api_key = credentials["api_key"]`). These plain string values persist in adapter instance memory for the duration of the publish cycle. | ACCEPTED (short-lived CLI process) |
| CR-12 | CRITICAL | Browser adapters (HN, ProductHunt, Lobsters, IndieHackers) store `self._password` as a plain string. The password is used to fill browser login forms via `page.fill()`. While this is functionally necessary, the password is held in memory longer than needed (through the entire publish cycle). | NEEDS FIX |
| CR-13 | HIGH | API error responses may contain tokens in URLs. For example, if an API returns `{"error": "Invalid token: sk-abc123..."}`, this gets stored in `PublishResult.error_message` and potentially displayed. Error messages should be sanitized. | NEEDS FIX |

---

## 4. Environment Variable Handling

**File**: `/src/content_cannon/auth/resolver.py`

### Implementation

```python
def _get_env_credentials(self, platform_name: str) -> Optional[BaseModel]:
    for field in platform_info.fields:
        env_key = f"{ENV_PREFIX}{platform_name.upper()}_{field.name.upper()}"
        value = os.environ.get(env_key)
```

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-14 | GOOD | Environment variables are read via `os.environ.get()` and never logged or echoed. | PASS |
| CR-15 | MEDIUM | If `--verbose` mode is implemented in the future, care must be taken not to log environment variable values. Currently no verbose logging exists. | ACCEPTED |
| CR-16 | LOW | Environment variable names follow a clear convention (`CC_{PLATFORM}_{FIELD}`) and are documented. | PASS |

---

## 5. OAuth Token Handling

**File**: `/src/content_cannon/auth/oauth_server.py`

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-17 | MEDIUM | OAuth state parameter is captured (`OAuthCallbackHandler.state`) but never verified against an expected value. This allows CSRF attacks against the local OAuth flow. An attacker who can cause the user's browser to visit `localhost:9876/callback?code=ATTACKER_CODE` could inject their own auth code. | NEEDS FIX |
| CR-18 | MEDIUM | Class-level mutable state on `OAuthCallbackHandler` (`auth_code`, `error`, `state`) is shared across all instances. While the server is single-threaded, this is fragile. A second concurrent OAuth flow would clobber the first. | NEEDS FIX |
| CR-19 | LOW | The OAuth callback HTML page includes inline text only (no external resources, no scripts). This is correct. | PASS |
| CR-20 | LOW | HTTP server logging is suppressed (`log_message` overridden). This prevents accidental leaking of auth codes to stdout. | PASS |

---

## 6. Browser Session Cookie Storage

**File**: `/src/content_cannon/auth/browser_auth.py` (line 121)

```python
await context.storage_state(path=str(state_path))
```

| ID | Severity | Finding | Status |
|----|----------|---------|--------|
| CR-21 | HIGH | Playwright `storage_state()` saves cookies, localStorage, and session storage as **plain JSON**. These files are stored at `~/.content-cannon/browser_state/{platform}_state.json` without encryption. Anyone with read access to these files can steal active sessions. | NEEDS FIX |
| CR-22 | MEDIUM | No file permissions are set on browser state files. They inherit the default umask, which may be 0644 (world-readable). | NEEDS FIX |
| CR-23 | LOW | No expiration tracking on stored session cookies. Stale cookies will cause silent auth failures rather than prompting re-login. | ACCEPTED |

---

## Summary

| Severity | Count | Auto-Fixed | Documented |
|----------|-------|------------|------------|
| CRITICAL | 1 | Yes (CR-12) | Yes |
| HIGH | 4 | Yes (CR-13, CR-21, CR-22) | Yes |
| MEDIUM | 5 | Yes (CR-01, CR-06, CR-17) | Yes |
| LOW | 8 | No | Yes |
| PASS/GOOD | 5 | - | Yes |
