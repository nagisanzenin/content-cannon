"""Fernet-encrypted credential storage."""

import json
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from content_cannon.constants import (
    DEFAULT_CONFIG_DIR,
    DEFAULT_CREDENTIALS_PATH,
    DEFAULT_MASTER_KEY_PATH,
)
from content_cannon.exceptions import EncryptionError
from content_cannon.models.credentials import CredentialStore


class EncryptedCredentialStore:
    """Manages Fernet-encrypted credential storage on disk."""

    def __init__(
        self,
        key_path: Path | None = None,
        cred_path: Path | None = None,
    ) -> None:
        self.key_path = key_path or DEFAULT_MASTER_KEY_PATH
        self.cred_path = cred_path or DEFAULT_CREDENTIALS_PATH

    def ensure_directories(self) -> None:
        """Ensure the config directory and required subdirectories exist with secure permissions."""
        config_dir = self.key_path.parent
        config_dir.mkdir(parents=True, exist_ok=True)
        # Set directory to owner-only access (0700) to protect key and credential files
        os.chmod(config_dir, 0o700)

    def generate_key(self, force: bool = False) -> Path:
        """Generate a new Fernet master key and save to disk with secure permissions."""
        self.ensure_directories()
        if self.key_path.exists() and not force:
            return self.key_path

        key = Fernet.generate_key()
        # Create file with 0600 permissions atomically to avoid exposure window
        fd = os.open(str(self.key_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, key)
        finally:
            os.close(fd)
        return self.key_path

    def _get_fernet(self) -> Fernet:
        """Load the Fernet key from disk and return a Fernet instance."""
        if not self.key_path.exists():
            raise EncryptionError(
                f"Master key not found at {self.key_path}. "
                "Run 'content-cannon config init' first."
            )
        try:
            with open(self.key_path, "rb") as f:
                key = f.read().strip()
            return Fernet(key)
        except Exception as e:
            raise EncryptionError(f"Failed to load master key: {e}") from e

    def load(self) -> CredentialStore:
        """Load and decrypt credentials from disk."""
        if not self.cred_path.exists():
            return CredentialStore()

        fernet = self._get_fernet()
        try:
            with open(self.cred_path, "rb") as f:
                encrypted_data = f.read()
            decrypted = fernet.decrypt(encrypted_data)
            data = json.loads(decrypted.decode("utf-8"))
            return CredentialStore.from_serializable_dict(data)
        except InvalidToken:
            raise EncryptionError(
                "Failed to decrypt credentials. The master key may have changed. "
                "Re-run 'content-cannon auth add' to re-enter credentials."
            )
        except json.JSONDecodeError:
            raise EncryptionError(
                "Credential file is corrupted. "
                "Delete it and re-add credentials."
            )

    def save(self, credentials: CredentialStore) -> None:
        """Encrypt and save credentials to disk with secure permissions."""
        self.ensure_directories()
        fernet = self._get_fernet()

        data = credentials.to_serializable_dict()
        json_bytes = json.dumps(data, indent=2).encode("utf-8")
        encrypted = fernet.encrypt(json_bytes)

        # Create file with 0600 permissions atomically to avoid exposure window
        fd = os.open(str(self.cred_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, encrypted)
        finally:
            os.close(fd)

    def delete_platform(self, platform_name: str) -> bool:
        """Remove credentials for a specific platform."""
        store = self.load()
        if not store.has_platform(platform_name):
            return False
        store.set_platform(platform_name, None)  # type: ignore[arg-type]
        self.save(store)
        return True

    def has_key(self) -> bool:
        """Check if the master key file exists."""
        return self.key_path.exists()

    def has_credentials(self) -> bool:
        """Check if the credentials file exists."""
        return self.cred_path.exists()
