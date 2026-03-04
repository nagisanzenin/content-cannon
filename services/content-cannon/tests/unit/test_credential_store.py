"""Tests for credential encryption and storage."""

import pytest
from pathlib import Path

from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.models.credentials import (
    CredentialStore,
    DevtoCredentials,
    RedditCredentials,
)


class TestEncryptedCredentialStore:
    def test_generate_key(self, temp_dir: Path) -> None:
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        key_path = store.generate_key()
        assert key_path.exists()
        # Check file permissions (Unix only)
        import stat
        mode = key_path.stat().st_mode
        assert mode & stat.S_IROTH == 0  # No other read
        assert mode & stat.S_IWOTH == 0  # No other write

    def test_save_and_load(self, temp_dir: Path) -> None:
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            devto=DevtoCredentials(api_key="test-api-key-12345"),
        )
        store.save(creds)

        loaded = store.load()
        assert loaded.devto is not None
        assert loaded.devto.api_key.get_secret_value() == "test-api-key-12345"

    def test_load_empty(self, temp_dir: Path) -> None:
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        loaded = store.load()
        assert loaded.devto is None
        assert loaded.reddit is None
        assert loaded.configured_platforms() == []

    def test_save_multiple_platforms(self, temp_dir: Path) -> None:
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            devto=DevtoCredentials(api_key="devto-key"),
            reddit=RedditCredentials(
                client_id="reddit-id",
                client_secret="reddit-secret",
                username="testuser",
                password="testpass",
            ),
        )
        store.save(creds)

        loaded = store.load()
        assert loaded.devto is not None
        assert loaded.reddit is not None
        assert loaded.reddit.username == "testuser"
        assert len(loaded.configured_platforms()) == 2

    def test_delete_platform(self, temp_dir: Path) -> None:
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            devto=DevtoCredentials(api_key="devto-key"),
        )
        store.save(creds)

        result = store.delete_platform("devto")
        assert result is True

        loaded = store.load()
        assert loaded.devto is None

    def test_delete_nonexistent_platform(self, temp_dir: Path) -> None:
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore()
        store.save(creds)

        result = store.delete_platform("twitter")
        assert result is False

    def test_has_key(self, temp_dir: Path) -> None:
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        assert store.has_key() is False
        store.generate_key()
        assert store.has_key() is True
