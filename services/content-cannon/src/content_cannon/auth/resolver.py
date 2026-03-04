"""Credential resolver: env vars > encrypted store."""

import os
from typing import Optional

from pydantic import BaseModel

from content_cannon.auth.fields import PLATFORM_CREDENTIAL_FIELDS
from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.constants import ENV_PREFIX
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

# Mapping platform name -> credential model class
CREDENTIAL_MODEL_MAP: dict[str, type[BaseModel]] = {
    "reddit": RedditCredentials,
    "devto": DevtoCredentials,
    "twitter": TwitterCredentials,
    "linkedin": LinkedInCredentials,
    "hashnode": HashnodeCredentials,
    "medium": MediumCredentials,
    "hn": BrowserCredentials,
    "producthunt": BrowserCredentials,
    "lobsters": BrowserCredentials,
    "indiehackers": BrowserCredentials,
}


class CredentialResolver:
    """Resolves credentials from environment variables or encrypted store.

    Environment variables take precedence over the encrypted store.
    Env var naming: CC_{PLATFORM}_{FIELD} (e.g., CC_REDDIT_CLIENT_ID)
    """

    def __init__(self, store: EncryptedCredentialStore) -> None:
        self.store = store
        self._cache: Optional[CredentialStore] = None

    def _get_store(self) -> CredentialStore:
        """Load credential store, caching the result."""
        if self._cache is None:
            self._cache = self.store.load()
        return self._cache

    def invalidate_cache(self) -> None:
        """Clear the cached credential store."""
        self._cache = None

    def _get_env_credentials(self, platform_name: str) -> Optional[BaseModel]:
        """Try to build credentials from environment variables."""
        platform_info = PLATFORM_CREDENTIAL_FIELDS.get(platform_name)
        if not platform_info:
            return None

        env_values: dict[str, str] = {}
        has_any = False

        for field in platform_info.fields:
            env_key = f"{ENV_PREFIX}{platform_name.upper()}_{field.name.upper()}"
            value = os.environ.get(env_key)
            if value:
                env_values[field.name] = value
                has_any = True
            elif field.required:
                # If any required field is missing from env, can't build from env
                if has_any:
                    # Some fields present but not all required ones
                    return None
                return None

        if not has_any:
            return None

        model_cls = CREDENTIAL_MODEL_MAP.get(platform_name)
        if model_cls is None:
            return None

        try:
            return model_cls.model_validate(env_values)
        except Exception:
            return None

    def get_credentials(self, platform_name: str) -> Optional[BaseModel]:
        """Get credentials for a platform (env vars > encrypted store)."""
        # Try environment variables first
        env_creds = self._get_env_credentials(platform_name)
        if env_creds is not None:
            return env_creds

        # Fall back to encrypted store
        store = self._get_store()
        return store.get_platform(platform_name)

    def get_credential_source(self, platform_name: str) -> str:
        """Determine where credentials come from for a platform."""
        if self._get_env_credentials(platform_name) is not None:
            return "env vars"

        store = self._get_store()
        if store.has_platform(platform_name):
            return "encrypted"

        return "not set"

    def has_credentials(self, platform_name: str) -> bool:
        """Check if credentials are available for a platform."""
        return self.get_credentials(platform_name) is not None

    def get_all_configured(self) -> dict[str, str]:
        """Return a dict of platform_name -> source for all configured platforms."""
        result: dict[str, str] = {}
        for platform_name in PLATFORM_CREDENTIAL_FIELDS:
            source = self.get_credential_source(platform_name)
            if source != "not set":
                result[platform_name] = source
        return result
