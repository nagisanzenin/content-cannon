"""Integration tests for credential encryption/decryption round-trip.

Validates:
- Key generation produces valid Fernet key files
- Encrypt -> decrypt round-trip preserves all credential values
- Multiple platforms can be stored simultaneously
- SecretStr fields survive serialization round-trip
- Deletion of individual platform credentials works
- Error handling for corrupted files and wrong keys
- File permissions are restrictive (0o600)
"""

import json
import stat
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.exceptions import EncryptionError
from content_cannon.models.credentials import (
    BrowserCredentials,
    CredentialStore,
    DevtoCredentials,
    HashnodeCredentials,
    LinkedInCredentials,
    MediumCredentials,
    RedditCredentials,
    TwitterCredentials,
)


class TestKeyGeneration:
    """Tests for master key generation."""

    def test_generate_key_creates_file(self, temp_dir: Path):
        """generate_key should create a key file."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        key_path = store.generate_key()
        assert key_path.exists()
        assert key_path == temp_dir / "master.key"

    def test_key_file_permissions(self, temp_dir: Path):
        """Key file must be readable only by owner (0o600)."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()
        mode = (temp_dir / "master.key").stat().st_mode
        assert mode & stat.S_IROTH == 0, "Other users should not have read access"
        assert mode & stat.S_IWOTH == 0, "Other users should not have write access"
        assert mode & stat.S_IRGRP == 0, "Group should not have read access"

    def test_key_is_valid_fernet_key(self, temp_dir: Path):
        """Generated key should be a valid Fernet key."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()
        key_bytes = (temp_dir / "master.key").read_bytes().strip()
        # Should not raise
        f = Fernet(key_bytes)
        assert f.encrypt(b"test") is not None

    def test_generate_key_idempotent(self, temp_dir: Path):
        """Calling generate_key twice without force should keep the original key."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()
        original_key = (temp_dir / "master.key").read_bytes()

        store.generate_key()  # Should not overwrite
        assert (temp_dir / "master.key").read_bytes() == original_key

    def test_generate_key_force_overwrites(self, temp_dir: Path):
        """Calling generate_key(force=True) should create a new key."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()
        original_key = (temp_dir / "master.key").read_bytes()

        store.generate_key(force=True)
        new_key = (temp_dir / "master.key").read_bytes()
        assert new_key != original_key


class TestEncryptDecryptRoundTrip:
    """Tests for encrypt/decrypt round-trip of credentials."""

    def test_single_platform_roundtrip(self, temp_dir: Path):
        """Save and load a single platform's credentials."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            devto=DevtoCredentials(api_key="devto-secret-key-12345"),
        )
        store.save(creds)

        loaded = store.load()
        assert loaded.devto is not None
        assert loaded.devto.api_key.get_secret_value() == "devto-secret-key-12345"

    def test_all_api_platforms_roundtrip(self, temp_dir: Path):
        """Save and load credentials for all API platforms."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            reddit=RedditCredentials(
                client_id="reddit-client-id",
                client_secret="reddit-client-secret",
                username="testuser",
                password="testpass",
            ),
            devto=DevtoCredentials(api_key="devto-api-key"),
            twitter=TwitterCredentials(
                api_key="twitter-key",
                api_secret="twitter-secret",
                access_token="access-token",
                access_secret="access-secret",
            ),
            linkedin=LinkedInCredentials(access_token="linkedin-token"),
            hashnode=HashnodeCredentials(
                api_token="hashnode-token",
                publication_id="pub-id-123",
            ),
            medium=MediumCredentials(integration_token="medium-token"),
        )
        store.save(creds)

        loaded = store.load()
        assert loaded.reddit is not None
        assert loaded.reddit.client_id.get_secret_value() == "reddit-client-id"
        assert loaded.reddit.client_secret.get_secret_value() == "reddit-client-secret"
        assert loaded.reddit.username == "testuser"
        assert loaded.reddit.password.get_secret_value() == "testpass"

        assert loaded.devto is not None
        assert loaded.devto.api_key.get_secret_value() == "devto-api-key"

        assert loaded.twitter is not None
        assert loaded.twitter.api_key.get_secret_value() == "twitter-key"
        assert loaded.twitter.api_secret.get_secret_value() == "twitter-secret"
        assert loaded.twitter.access_token.get_secret_value() == "access-token"
        assert loaded.twitter.access_secret.get_secret_value() == "access-secret"

        assert loaded.linkedin is not None
        assert loaded.linkedin.access_token.get_secret_value() == "linkedin-token"

        assert loaded.hashnode is not None
        assert loaded.hashnode.api_token.get_secret_value() == "hashnode-token"
        assert loaded.hashnode.publication_id == "pub-id-123"

        assert loaded.medium is not None
        assert loaded.medium.integration_token.get_secret_value() == "medium-token"

        assert len(loaded.configured_platforms()) == 6

    def test_browser_platforms_roundtrip(self, temp_dir: Path):
        """Save and load credentials for browser-based platforms."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            hn=BrowserCredentials(username="hn-user", password="hn-pass"),
            producthunt=BrowserCredentials(email="ph@example.com", password="ph-pass"),
            lobsters=BrowserCredentials(email="lob@example.com", password="lob-pass"),
            indiehackers=BrowserCredentials(email="ih@example.com", password="ih-pass"),
        )
        store.save(creds)

        loaded = store.load()
        assert loaded.hn is not None
        assert loaded.hn.username == "hn-user"
        assert loaded.hn.password.get_secret_value() == "hn-pass"

        assert loaded.producthunt is not None
        assert loaded.producthunt.email == "ph@example.com"
        assert loaded.producthunt.password.get_secret_value() == "ph-pass"

        assert loaded.lobsters is not None
        assert loaded.indiehackers is not None
        assert len(loaded.configured_platforms()) == 4

    def test_empty_store_roundtrip(self, temp_dir: Path):
        """Empty credential store should save and load as empty."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore()
        store.save(creds)

        loaded = store.load()
        assert loaded.configured_platforms() == []

    def test_load_without_cred_file_returns_empty(self, temp_dir: Path):
        """Loading when no credential file exists should return empty store."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        loaded = store.load()
        assert loaded.configured_platforms() == []

    def test_credential_file_permissions(self, temp_dir: Path):
        """Credential file must have restrictive permissions (0o600)."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(devto=DevtoCredentials(api_key="test"))
        store.save(creds)

        mode = (temp_dir / "credentials.enc").stat().st_mode
        assert mode & stat.S_IROTH == 0, "Other users should not have read access"
        assert mode & stat.S_IWOTH == 0, "Other users should not have write access"


class TestCredentialDeletion:
    """Tests for deleting individual platform credentials."""

    def test_delete_existing_platform(self, temp_dir: Path):
        """Deleting an existing platform should remove only that platform."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            devto=DevtoCredentials(api_key="devto-key"),
            reddit=RedditCredentials(
                client_id="id", client_secret="secret",
                username="user", password="pass",
            ),
        )
        store.save(creds)

        result = store.delete_platform("devto")
        assert result is True

        loaded = store.load()
        assert loaded.devto is None
        assert loaded.reddit is not None  # Reddit should remain

    def test_delete_nonexistent_platform(self, temp_dir: Path):
        """Deleting a nonexistent platform should return False."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore()
        store.save(creds)

        result = store.delete_platform("twitter")
        assert result is False


class TestErrorHandling:
    """Tests for error scenarios."""

    def test_load_without_key_raises(self, temp_dir: Path):
        """Loading without a key file should raise EncryptionError."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        # Write a fake credential file without generating a key
        (temp_dir / "credentials.enc").write_bytes(b"fake-encrypted-data")

        with pytest.raises(EncryptionError, match="Master key not found"):
            store.load()

    def test_wrong_key_raises(self, temp_dir: Path):
        """Decrypting with a different key should raise EncryptionError."""
        store1 = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store1.generate_key()
        creds = CredentialStore(devto=DevtoCredentials(api_key="test"))
        store1.save(creds)

        # Overwrite with a different key
        new_key = Fernet.generate_key()
        (temp_dir / "master.key").write_bytes(new_key)

        with pytest.raises(EncryptionError, match="decrypt"):
            store1.load()

    def test_corrupted_credential_file(self, temp_dir: Path):
        """Corrupted credential file should raise EncryptionError."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        # Write garbage that is valid Fernet but not valid JSON
        fernet = Fernet((temp_dir / "master.key").read_bytes().strip())
        (temp_dir / "credentials.enc").write_bytes(fernet.encrypt(b"not-json"))

        with pytest.raises(EncryptionError, match="corrupted"):
            store.load()

    def test_has_key_and_has_credentials(self, temp_dir: Path):
        """has_key and has_credentials should report file existence correctly."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        assert store.has_key() is False
        assert store.has_credentials() is False

        store.generate_key()
        assert store.has_key() is True
        assert store.has_credentials() is False

        creds = CredentialStore(devto=DevtoCredentials(api_key="test"))
        store.save(creds)
        assert store.has_credentials() is True
