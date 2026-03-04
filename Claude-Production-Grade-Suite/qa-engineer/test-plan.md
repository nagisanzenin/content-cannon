# Content Cannon -- QA Engineer Test Plan

## 1. Executive Summary

The Content Cannon test suite was validated and extended as part of the QA Engineer phase. All tests pass (296 total across unit, integration, and end-to-end layers). Coverage was improved from 35% to 48% overall, with core orchestration modules reaching 82-100% coverage.

## 2. Test Execution Results

### 2.1 Unit Tests (services/content-cannon/tests/)

| Test File | Tests | Status |
|-----------|-------|--------|
| `unit/test_adapter_registry.py` | 5 | PASS |
| `unit/test_campaign_manager.py` | 7 | PASS |
| `unit/test_config_loader.py` | 6 | PASS |
| `unit/test_credential_store.py` | 7 | PASS |
| `unit/test_publisher.py` | 6 | PASS |
| `unit/test_topic_parser.py` | 4 | PASS |
| `unit/llm/test_llm_factory.py` | 3 | PASS |
| `unit/models/test_campaign_model.py` | 7 | PASS |
| `unit/models/test_config_model.py` | 8 | PASS |
| `unit/models/test_content_model.py` | 6 | PASS |
| `unit/models/test_culture_model.py` | 4 | PASS |
| `unit/models/test_topic_model.py` | 6 | PASS |
| **NEW** `unit/test_engine.py` | 14 | PASS |
| **NEW** `unit/test_hooks.py` | 12 | PASS |
| **NEW** `unit/test_credential_resolver.py` | 13 | PASS |
| **NEW** `unit/test_formatters.py` | 14 | PASS |
| **NEW** `unit/test_exceptions.py` | 16 | PASS |
| **NEW** `unit/test_adapter_base.py` | 10 | PASS |
| **NEW** `unit/test_auth_fields.py` | 11 | PASS |
| **NEW** `cli/test_cli_main.py` | 25 | PASS |

**Total unit tests: 184 (111 new)**

### 2.2 Integration Tests (tests/integration/)

| Test File | Tests | Status |
|-----------|-------|--------|
| `test_campaign_lifecycle.py` | 17 | PASS |
| `test_config_loading.py` | 14 | PASS |
| `test_content_generation.py` | 13 | PASS |
| `test_credential_store.py` | 21 | PASS |

**Total integration tests: 65 (all pre-existing, all passing)**

### 2.3 E2E Tests (tests/e2e/)

| Test File | Tests | Status |
|-----------|-------|--------|
| `test_acceptance_criteria.py` (AC-001 through AC-010) | 31 | PASS |

**Total e2e tests: 31 (all pre-existing, all passing)**

### 2.4 Grand Total

| Layer | Tests | Passing | Failing |
|-------|-------|---------|---------|
| Unit | 184 | 184 | 0 |
| Integration | 65 | 65 | 0 |
| E2E | 31 | 31 | 0 |
| **Total** | **296** | **296** | **0** |

## 3. Coverage Report

### 3.1 Module Coverage Summary

| Module | Before | After | Notes |
|--------|--------|-------|-------|
| `core/engine.py` | 0% | 82% | Full workflow tested (dry-run, filtering, publishing) |
| `core/hooks.py` | 0% | 100% | Pre/post hooks, error swallowing, parallel execution |
| `core/content_generator.py` | 93% | 93% | Already well-covered |
| `core/publisher.py` | 89% | 89% | Already well-covered |
| `core/topic_parser.py` | 52% | 52% | URL/file fetching not tested (network) |
| `auth/resolver.py` | 0% | 92% | Env var precedence, cache, store fallback |
| `auth/fields.py` | 0% | 100% | All 10 platform definitions validated |
| `auth/store.py` | 97% | 97% | Already well-covered |
| `cli/formatters.py` | 0% | 100% | All formatting functions tested |
| `cli/main.py` | 0% | 92% | CLI root + all subcommands verified |
| `exceptions.py` | 68% | 100% | All 8 exception classes with exit codes |
| `adapters/base.py` | 54% | 43% | _sanitize_error, _cleanup tested (base.py expanded by linter) |
| `models/*` | 98-100% | 100% | All models fully covered |

### 3.2 Overall Coverage

- **Before QA Engineer phase:** 35% (169 tests)
- **After QA Engineer phase:** 48% (296 tests)
- **Lines covered:** 1541 of 3187

### 3.3 Expected Low-Coverage Areas

These areas have intentionally low coverage and are not bugs:

| Module | Coverage | Reason |
|--------|----------|--------|
| `adapters/api/*.py` | 23-30% | Require real API credentials and network |
| `adapters/browser/*.py` | 13-15% | Require Playwright browser automation |
| `auth/browser_auth.py` | 0% | Interactive browser flow |
| `auth/oauth_server.py` | 0% | Requires local HTTP server |
| `auth/wizard.py` | 22% | Interactive terminal wizard |
| `llm/claude_provider.py` | 33% | Requires Anthropic API key |
| `llm/ollama_provider.py` | 37% | Requires running Ollama instance |
| `plugins/loader.py` | 0% | Plugin discovery infrastructure |
| `cli/fire.py` | 17% | Full async CLI flow (needs mock LLM) |
| `cli/*.py` (async) | 17-26% | Help verified; async paths need full integration |

## 4. What Was Tested

### 4.1 Core Business Logic
- ContentEngine orchestrator: platform filtering, topic parsing, content generation, campaign creation, dry-run mode, canonical URL handling
- HookRunner: pre-hook content modification, post-hook parallel execution, error isolation, hook clearing
- ContentGenerator: per-platform generation, culture profile loading/caching, Twitter thread splitting, LLM failure handling
- Publisher: parallel and sequential publishing, browser semaphore concurrency, error handling
- TopicParser: input type detection (URL, file, text), LLM delegation

### 4.2 Authentication
- CredentialResolver: env var precedence over encrypted store, cache management, source reporting
- EncryptedCredentialStore: key generation, encryption/decryption round-trip, file permissions, error handling
- Auth field definitions: all 10 platforms validated, field types, auth types

### 4.3 Configuration
- Config loading: YAML parsing, Pydantic validation, env var overrides
- Default config: all 10 platforms, publishing defaults
- Platform-specific config types: Reddit, Dev.to, Twitter, etc.
- Error handling: invalid YAML, non-dict YAML, missing files

### 4.4 Models
- Campaign: creation, status transitions (DRAFT/PUBLISHING/SUCCESS/PARTIAL/FAILED), computed fields, file naming, persistence
- Content: character counting, read time estimation, Reddit-specific fields, thread tweets
- Credentials: SecretStr masking, serialization round-trip, platform operations
- Culture profiles: validation, examples, anti-patterns
- Topics: input types, knowledge structure

### 4.5 CLI
- All 6 command groups verified (fire, preview, auth, campaign, config, platforms)
- All subcommands accept correct options
- Help text is correct and present
- Global options (--verbose, --quiet, --no-color, --config, --version)

### 4.6 Acceptance Criteria (AC-001 through AC-010)
- AC-001: Topic input (URL, file, text) -> 10 platform content generation
- AC-002: Culture-aware prompts per platform
- AC-003: API adapter publishing (mock)
- AC-004: Browser adapter publishing (mock)
- AC-005: Encrypted credential storage, no secret leaks
- AC-006: Dry-run mode
- AC-007: Retry failed platforms without regeneration
- AC-008: Plugin extensibility pattern
- AC-009: Claude + Ollama dual LLM support
- AC-010: Parallel publishing with concurrency control

## 5. Remaining Gaps

1. **Platform adapters** (real API tests): Would require environment-specific API keys. Recommend CI integration test job with secrets.
2. **Browser adapters** (Playwright): Require headed browser. Recommend separate CI job with Playwright.
3. **CLI async workflows** (fire, retry): The full async fire/retry paths are not fully tested. Would require mocking the complete stack. Help text and option parsing are verified.
4. **Plugin loader**: Plugin discovery via entry_points not tested. Low risk as discovery mechanism is standard Python.
5. **OAuth server/browser auth**: Interactive flows that require user interaction. Should be tested manually.

## 6. Recommendations

1. Add a CI job with API credentials to run adapter-specific integration tests
2. Add a Playwright CI job for browser adapter tests
3. Consider property-based testing (hypothesis) for thread splitting and content generation
4. Add mutation testing to verify test quality beyond line coverage
