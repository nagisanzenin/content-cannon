"""Base adapter ABCs: BaseAdapter, APIAdapter, BrowserAdapter."""

import json
import os
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Optional

from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult

# Patterns that may indicate sensitive data in error responses
_SENSITIVE_PATTERNS = [
    # Bearer tokens in headers / text
    re.compile(r"(Bearer\s+)\S+", re.IGNORECASE),
    # Authorization header values
    re.compile(r"(Authorization[:\s]+)\S+", re.IGNORECASE),
    # Key=value style credentials (api_key=xxx, token: xxx, etc.)
    re.compile(
        r"((?:api[_-]?key|token|secret|password|access[_-]?token|client[_-]?secret)"
        r"[=:\s]+)\S+",
        re.IGNORECASE,
    ),
    # Tokens embedded in URLs as query parameters
    re.compile(
        r"([?&](?:api[_-]?key|token|secret|access[_-]?token|key|auth)=)[^&\s]+",
        re.IGNORECASE,
    ),
    # OAuth signature / nonce values in URLs
    re.compile(
        r"(oauth_\w+=)[^&\s,\"]+",
        re.IGNORECASE,
    ),
]
_MAX_ERROR_LENGTH = 500


class BaseAdapter(ABC):
    """Base interface all platform adapters must implement."""

    platform_name: str = ""
    platform_type: str = ""  # "api" or "browser"
    display_name: str = ""

    @abstractmethod
    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Initialize authentication with platform credentials.

        Args:
            credentials: Dict of credential key-value pairs.
        """
        ...

    @abstractmethod
    async def validate_credentials(self) -> bool:
        """Verify that stored credentials are valid and have write access.

        Returns:
            True if credentials are valid.
        """
        ...

    @abstractmethod
    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish content to the platform.

        Args:
            content: The generated content to publish.

        Returns:
            PublishResult with URL or error.
        """
        ...

    @abstractmethod
    def preview(self, content: GeneratedContent) -> str:
        """Return a Rich-formatted string for terminal preview.

        Args:
            content: The generated content to preview.

        Returns:
            Rich-formatted string.
        """
        ...

    def get_culture_profile_path(self) -> str:
        """Return path to this adapter's culture profile YAML."""
        return f"culture_profiles/{self.platform_name}.yaml"


class APIAdapter(BaseAdapter):
    """Base for platforms with direct API access."""

    platform_type = "api"
    _client: Any = None  # httpx.AsyncClient set by subclasses

    @staticmethod
    def _sanitize_error(text: str) -> str:
        """Sanitize API error text to prevent token/key leakage in output.

        Truncates long responses and redacts patterns that look like credentials
        such as Bearer tokens, API keys in headers/URLs, OAuth parameters, etc.

        Args:
            text: Raw error text from API response.

        Returns:
            Sanitized error string safe for display.
        """
        if len(text) > _MAX_ERROR_LENGTH:
            text = text[:_MAX_ERROR_LENGTH] + "... (truncated)"
        for pattern in _SENSITIVE_PATTERNS:
            text = pattern.sub(r"\1[REDACTED]", text)
        return text

    async def close(self) -> None:
        """Close the underlying httpx.AsyncClient to release connections."""
        if self._client is not None:
            try:
                await self._client.aclose()
            except Exception:
                pass
            self._client = None


class BrowserAdapter(BaseAdapter):
    """Base for platforms requiring browser automation."""

    platform_type = "browser"
    _pw: Any = None
    _browser: Any = None
    _context: Any = None

    @staticmethod
    def _get_fernet() -> Any:
        """Load the Fernet cipher from the credential store's master key.

        Returns:
            A Fernet instance for encrypting/decrypting browser state, or None
            if the master key is not available.
        """
        try:
            from cryptography.fernet import Fernet
            from content_cannon.constants import DEFAULT_MASTER_KEY_PATH

            if not DEFAULT_MASTER_KEY_PATH.exists():
                return None
            with open(DEFAULT_MASTER_KEY_PATH, "rb") as f:
                key = f.read().strip()
            return Fernet(key)
        except Exception:
            return None

    @staticmethod
    def _decrypt_state_file(state_path: Path) -> Optional[str]:
        """Decrypt an encrypted browser state file to a temporary plain JSON path.

        If the file is already plain JSON (legacy/unencrypted), it is used as-is.

        Args:
            state_path: Path to the (possibly encrypted) state file.

        Returns:
            Path string to a temporary decrypted state file, or None on failure.
        """
        if not state_path.exists():
            return None

        raw = state_path.read_bytes()

        # Try to decrypt with Fernet first
        fernet = BrowserAdapter._get_fernet()
        if fernet is not None:
            try:
                decrypted = fernet.decrypt(raw)
                # Write to a temp file for Playwright to read
                tmp_path = state_path.parent / f".tmp_{state_path.name}"
                fd = os.open(str(tmp_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                try:
                    os.write(fd, decrypted)
                finally:
                    os.close(fd)
                return str(tmp_path)
            except Exception:
                pass

        # Fall back: assume plain JSON (legacy migration path)
        try:
            json.loads(raw)
            return str(state_path)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

    @staticmethod
    def _encrypt_state_file(state_path: Path) -> None:
        """Encrypt a browser state JSON file in-place using Fernet.

        Also cleans up any temporary decrypted file. Sets 0600 permissions.

        Args:
            state_path: Path to the plain JSON state file written by Playwright.
        """
        if not state_path.exists():
            return

        fernet = BrowserAdapter._get_fernet()
        if fernet is None:
            # No master key available; set restrictive permissions at minimum
            try:
                os.chmod(str(state_path), 0o600)
            except OSError:
                pass
            return

        try:
            plain_data = state_path.read_bytes()
            encrypted = fernet.encrypt(plain_data)
            fd = os.open(str(state_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, encrypted)
            finally:
                os.close(fd)
        except Exception:
            # If encryption fails, at least restrict permissions
            try:
                os.chmod(str(state_path), 0o600)
            except OSError:
                pass

        # Clean up temp decrypted file if it exists
        tmp_path = state_path.parent / f".tmp_{state_path.name}"
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass

    async def _get_context(self, headed: bool = False, state_path: Optional[Path] = None):  # type: ignore[no-untyped-def]
        """Get or create a persistent browser context with saved cookies.

        If a state_path is provided and the file exists, it will be decrypted
        before passing to Playwright.

        Args:
            headed: Whether to run in headed mode.
            state_path: Path to saved (encrypted) browser state.

        Returns:
            A Playwright BrowserContext.
        """
        if self._context is not None:
            return self._context

        from playwright.async_api import async_playwright

        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(headless=not headed)

        context_kwargs: dict[str, Any] = {}
        if state_path and state_path.exists():
            decrypted_path = self._decrypt_state_file(state_path)
            if decrypted_path:
                context_kwargs["storage_state"] = decrypted_path

        self._context = await self._browser.new_context(**context_kwargs)
        return self._context

    async def _save_encrypted_state(self, state_path: Path) -> None:
        """Save browser state and encrypt the resulting file.

        Args:
            state_path: Path where state should be saved.
        """
        if self._context and state_path:
            await self._context.storage_state(path=str(state_path))
            self._encrypt_state_file(state_path)

    async def _cleanup(self) -> None:
        """Close browser context, browser, and Playwright process manager."""
        if self._context:
            try:
                await self._context.close()
            except Exception:
                pass
            self._context = None
        if self._browser:
            try:
                await self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._pw:
            try:
                await self._pw.stop()
            except Exception:
                pass
            self._pw = None

    async def close(self) -> None:
        """Public cleanup method matching APIAdapter interface."""
        await self._cleanup()
