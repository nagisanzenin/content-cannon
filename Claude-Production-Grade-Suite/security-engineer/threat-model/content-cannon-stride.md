# STRIDE Threat Model: Content Cannon

## System Overview

Content Cannon is a local Python CLI tool that:
1. Accepts user topic input (URL, file, text)
2. Sends topic to LLM (Claude API / Ollama) for content generation
3. Stores encrypted credentials (Fernet) for 10 platforms
4. Publishes content via API clients and Playwright browser automation
5. Saves campaign state as JSON files on disk

## Trust Boundaries

```
[User Terminal]
      |
      v
[CLI (Click)] -----------> [Config (YAML)]
      |                     [Credentials (Fernet-encrypted)]
      |                     [Campaign State (JSON)]
      v
[Content Engine]
      |
      +--------> [LLM Provider (Claude API / Ollama)]
      |                User topic --> LLM prompt --> generated content
      |
      +--------> [Platform Adapters]
      |             |
      |             +-- API Adapters (httpx) --> [Reddit, Dev.to, Twitter, LinkedIn, Hashnode, Medium]
      |             +-- Browser Adapters (Playwright) --> [HN, ProductHunt, Lobsters, IndieHackers]
      |
      +--------> [Credential Store]
                    |
                    +-- master.key (0600)
                    +-- credentials.enc (Fernet)
                    +-- browser_state/*.json (Playwright cookies)
```

## STRIDE Analysis

### S - Spoofing

| ID | Threat | Component | Risk | Mitigation Status |
|----|--------|-----------|------|-------------------|
| S-1 | Attacker steals master.key and decrypts all credentials | Credential Store | HIGH | PARTIAL - File has 0600 permissions, but no password-derived key protection |
| S-2 | Rogue plugin impersonates a built-in adapter | Plugin System | MEDIUM | NOT MITIGATED - No signature verification on plugins |
| S-3 | OAuth callback intercepted on localhost | OAuth Server | LOW | MITIGATED - Uses ephemeral localhost server, state parameter not verified |
| S-4 | Browser state files (.json) stolen to hijack sessions | Browser Auth | HIGH | PARTIAL - Files exist as plain JSON in ~/.content-cannon/browser_state/ |
| S-5 | Man-in-the-middle on LLM API calls | LLM Providers | LOW | MITIGATED - httpx/anthropic SDK use HTTPS by default |

### T - Tampering

| ID | Threat | Component | Risk | Mitigation Status |
|----|--------|-----------|------|-------------------|
| T-1 | Tampered credentials.enc detected on decryption | Credential Store | LOW | MITIGATED - Fernet provides authenticated encryption (HMAC) |
| T-2 | Tampered config.yaml causes unexpected behavior | Config Loader | MEDIUM | PARTIAL - Pydantic validates types but no integrity check on file |
| T-3 | Tampered campaign JSON files | Campaign Manager | LOW | NOT MITIGATED - No integrity verification on campaign files |
| T-4 | Malicious culture profile YAML loaded | Content Generator | MEDIUM | PARTIAL - Uses yaml.safe_load, Pydantic validates schema |
| T-5 | LLM response tampered (MITM on Ollama localhost) | LLM Providers | LOW | NOT MITIGATED - Ollama uses plain HTTP by default |

### R - Repudiation

| ID | Threat | Component | Risk | Mitigation Status |
|----|--------|-----------|------|-------------------|
| R-1 | No audit log of publishing actions | Publishing Engine | LOW | PARTIAL - Campaign records provide basic audit trail |
| R-2 | No log of credential changes | Credential Store | MEDIUM | NOT MITIGATED - No audit trail for credential add/remove |

### I - Information Disclosure

| ID | Threat | Component | Risk | Mitigation Status |
|----|--------|-----------|------|-------------------|
| I-1 | API keys logged to terminal in error messages | All Adapters | HIGH | CRITICAL - Error messages from API responses may contain tokens in URLs/headers |
| I-2 | Credentials exposed via Python debug output | Credential Models | LOW | MITIGATED - SecretStr used for all sensitive fields |
| I-3 | Browser state files contain session cookies in plain JSON | Browser Adapters | HIGH | NOT MITIGATED - Playwright storage_state saves cookies unencrypted |
| I-4 | Decrypted credentials held in memory without clearing | Credential Store | MEDIUM | NOT MITIGATED - Python GC does not guarantee memory clearing |
| I-5 | Campaign JSON may contain raw topic content with sensitive info | Campaign Manager | LOW | PARTIAL - User responsibility, but no redaction mechanism |
| I-6 | OAuth callback handler error description reflected to browser | OAuth Server | LOW | MITIGATED - Only reflects platform-provided error descriptions |
| I-7 | HN/browser adapter stores plaintext passwords in adapter instances | Browser Adapters | HIGH | CRITICAL - self._password stores plaintext string from decrypted SecretStr |

### D - Denial of Service

| ID | Threat | Component | Risk | Mitigation Status |
|----|--------|-----------|------|-------------------|
| D-1 | Concurrent Playwright instances exhaust memory | Browser Adapters | MEDIUM | MITIGATED - Semaphore limits to max_browser_concurrency (default 2) |
| D-2 | Large topic input causes LLM context overflow | Topic Parser | LOW | MITIGATED - Input truncated to 8000 chars |
| D-3 | Port 9876 already in use blocks OAuth flow | OAuth Server | LOW | NOT MITIGATED - No fallback port mechanism |
| D-4 | Rate limiting on platforms causes cascading failures | Publishing | LOW | MITIGATED - Per-platform error handling, retryable flag |

### E - Elevation of Privilege

| ID | Threat | Component | Risk | Mitigation Status |
|----|--------|-----------|------|-------------------|
| E-1 | Malicious plugin executes arbitrary code | Plugin System | HIGH | NOT MITIGATED - Plugins run with full process permissions |
| E-2 | LLM prompt injection via user topic input | LLM Providers | MEDIUM | NOT MITIGATED - User input directly embedded in prompts |
| E-3 | Malicious LLM response causes code execution | Content Generator | LOW | MITIGATED - Response parsed as JSON/text only, not eval'd |
| E-4 | Directory plugin loader adds arbitrary paths to sys.path | Plugin Loader | MEDIUM | PARTIAL - Path is removed after loading, but code already executed |
| E-5 | Path traversal via topic file input | Topic Parser | LOW | MITIGATED - Only reads file content, no execution |

## Critical Threat Summary

### Must Fix (Critical/High)

1. **I-7 / I-3**: Browser adapter instances store plaintext passwords and session cookies are unencrypted on disk
2. **S-1**: Master key protection relies solely on filesystem permissions (no password derivation)
3. **E-2**: No prompt injection mitigation on user topic input flowing to LLM
4. **I-1**: API error messages may leak tokens in URLs
5. **S-4**: Browser state files (session cookies) are not encrypted at rest

### Accept with Documentation (Medium)

1. **S-2**: Plugin system trust model (documented in plugin template)
2. **T-2**: Config file integrity (user controls their own machine)
3. **E-4**: Directory plugin loader sys.path manipulation
4. **R-2**: No credential change audit log

### Accept (Low)

1. **D-3**: OAuth port collision (rare edge case)
2. **T-5**: Ollama HTTP (localhost only)
3. **R-1**: Basic audit via campaign records
