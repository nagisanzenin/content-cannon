"""Unit tests for the CredentialResolver.

Validates:
- get_credentials returns env var credentials when set
- get_credentials falls back to encrypted store
- get_credentials returns None when no credentials available
- get_credential_source reports correct source
- has_credentials reports correctly
- get_all_configured lists all configured platforms
- invalidate_cache forces store reload
- Env var naming convention (CC_{PLATFORM}_{FIELD})
"""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from content_cannon.auth.resolver import CredentialResolver
from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.models.credentials import (
    CredentialStore,
    DevtoCredentials,
    RedditCredentials,
    BrowserCredentials,
)


def _make_store_mock(cred_store: CredentialStore | None = None) -> MagicMock:
    """Create a mock EncryptedCredentialStore."""
    store = MagicMock(spec=EncryptedCredentialStore)
    store.load.return_value = cred_store or CredentialStore()
    store.has_key.return_value = True
    store.has_credentials.return_value = True
    return store


class TestGetCredentialsFromStore:
    """Tests for credential retrieval from encrypted store."""

    def test_returns_credentials_from_store(self):
        """Should return credentials from the encrypted store."""
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="stored-devto-key"),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        creds = resolver.get_credentials("devto")

        assert creds is not None
        assert creds.api_key.get_secret_value() == "stored-devto-key"

    def test_returns_none_when_no_credentials(self):
        """Should return None when platform has no credentials."""
        store_mock = _make_store_mock(CredentialStore())
        resolver = CredentialResolver(store_mock)

        creds = resolver.get_credentials("devto")

        assert creds is None

    def test_caches_store_load(self):
        """Should only call store.load() once (caching)."""
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="cached-key"),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        resolver.get_credentials("devto")
        resolver.get_credentials("devto")

        store_mock.load.assert_called_once()


class TestGetCredentialsFromEnv:
    """Tests for credential retrieval from environment variables."""

    def test_env_vars_take_precedence(self, monkeypatch: pytest.MonkeyPatch):
        """Env vars should override the encrypted store."""
        # Store has different credentials
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="store-key"),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        # Set env var
        monkeypatch.setenv("CC_DEVTO_API_KEY", "env-key")

        creds = resolver.get_credentials("devto")

        assert creds is not None
        assert creds.api_key.get_secret_value() == "env-key"

    def test_env_vars_for_reddit(self, monkeypatch: pytest.MonkeyPatch):
        """All required Reddit env vars should build Reddit credentials."""
        store_mock = _make_store_mock()
        resolver = CredentialResolver(store_mock)

        monkeypatch.setenv("CC_REDDIT_CLIENT_ID", "env-client-id")
        monkeypatch.setenv("CC_REDDIT_CLIENT_SECRET", "env-client-secret")
        monkeypatch.setenv("CC_REDDIT_USERNAME", "env-user")
        monkeypatch.setenv("CC_REDDIT_PASSWORD", "env-pass")

        creds = resolver.get_credentials("reddit")

        assert creds is not None
        assert creds.client_id.get_secret_value() == "env-client-id"
        assert creds.username == "env-user"

    def test_partial_env_vars_returns_none(self, monkeypatch: pytest.MonkeyPatch):
        """Missing required env vars should not build partial credentials."""
        store_mock = _make_store_mock()
        resolver = CredentialResolver(store_mock)

        # Only set one of the required Reddit fields
        monkeypatch.setenv("CC_REDDIT_CLIENT_ID", "env-client-id")
        # Missing: CLIENT_SECRET, USERNAME, PASSWORD

        creds = resolver.get_credentials("reddit")

        # Should fall back to store (which is empty), so None
        assert creds is None

    def test_no_env_vars_falls_through_to_store(self, monkeypatch: pytest.MonkeyPatch):
        """With no env vars, should fall back to store."""
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="fallback-key"),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        creds = resolver.get_credentials("devto")

        assert creds is not None
        assert creds.api_key.get_secret_value() == "fallback-key"


class TestGetCredentialSource:
    """Tests for get_credential_source method."""

    def test_source_encrypted(self):
        """Should report 'encrypted' when only store has credentials."""
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="stored-key"),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        assert resolver.get_credential_source("devto") == "encrypted"

    def test_source_env_vars(self, monkeypatch: pytest.MonkeyPatch):
        """Should report 'env vars' when env variables are set."""
        store_mock = _make_store_mock()
        resolver = CredentialResolver(store_mock)

        monkeypatch.setenv("CC_DEVTO_API_KEY", "env-key")

        assert resolver.get_credential_source("devto") == "env vars"

    def test_source_not_set(self):
        """Should report 'not set' when no credentials exist."""
        store_mock = _make_store_mock()
        resolver = CredentialResolver(store_mock)

        assert resolver.get_credential_source("devto") == "not set"


class TestHasCredentials:
    """Tests for has_credentials method."""

    def test_has_credentials_true(self):
        """Should return True when credentials exist."""
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="key"),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        assert resolver.has_credentials("devto") is True

    def test_has_credentials_false(self):
        """Should return False when no credentials exist."""
        store_mock = _make_store_mock()
        resolver = CredentialResolver(store_mock)

        assert resolver.has_credentials("devto") is False


class TestGetAllConfigured:
    """Tests for get_all_configured method."""

    def test_lists_configured_platforms(self):
        """Should list all platforms that have credentials."""
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="key"),
            reddit=RedditCredentials(
                client_id="id", client_secret="secret",
                username="user", password="pass",
            ),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        configured = resolver.get_all_configured()

        assert "devto" in configured
        assert "reddit" in configured
        assert configured["devto"] == "encrypted"
        assert configured["reddit"] == "encrypted"

    def test_empty_store_returns_empty(self):
        """Should return empty dict when nothing is configured."""
        store_mock = _make_store_mock()
        resolver = CredentialResolver(store_mock)

        configured = resolver.get_all_configured()

        assert len(configured) == 0


class TestInvalidateCache:
    """Tests for cache invalidation."""

    def test_invalidate_cache_forces_reload(self):
        """invalidate_cache should force a store reload on next access."""
        cred_store = CredentialStore(
            devto=DevtoCredentials(api_key="key"),
        )
        store_mock = _make_store_mock(cred_store)
        resolver = CredentialResolver(store_mock)

        # First access loads the store
        resolver.get_credentials("devto")
        assert store_mock.load.call_count == 1

        # Invalidate cache
        resolver.invalidate_cache()

        # Next access should reload
        resolver.get_credentials("devto")
        assert store_mock.load.call_count == 2
