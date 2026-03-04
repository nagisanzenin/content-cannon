"""Credential models for encrypted storage."""

from typing import Optional

from pydantic import BaseModel, SecretStr


class RedditCredentials(BaseModel):
    """Reddit OAuth2 credentials."""

    client_id: SecretStr
    client_secret: SecretStr
    username: str
    password: SecretStr


class DevtoCredentials(BaseModel):
    """Dev.to API credentials."""

    api_key: SecretStr


class TwitterCredentials(BaseModel):
    """Twitter/X OAuth 1.0a credentials."""

    api_key: SecretStr
    api_secret: SecretStr
    access_token: SecretStr
    access_secret: SecretStr


class LinkedInCredentials(BaseModel):
    """LinkedIn OAuth2 credentials."""

    access_token: SecretStr


class HashnodeCredentials(BaseModel):
    """Hashnode API credentials."""

    api_token: SecretStr
    publication_id: str


class MediumCredentials(BaseModel):
    """Medium integration credentials."""

    integration_token: SecretStr


class BrowserCredentials(BaseModel):
    """Generic browser-based platform credentials."""

    username: Optional[str] = None
    email: Optional[str] = None
    password: SecretStr


class CredentialStore(BaseModel):
    """Top-level credential store (encrypted at rest as JSON)."""

    reddit: Optional[RedditCredentials] = None
    devto: Optional[DevtoCredentials] = None
    twitter: Optional[TwitterCredentials] = None
    linkedin: Optional[LinkedInCredentials] = None
    hashnode: Optional[HashnodeCredentials] = None
    medium: Optional[MediumCredentials] = None
    hn: Optional[BrowserCredentials] = None
    producthunt: Optional[BrowserCredentials] = None
    lobsters: Optional[BrowserCredentials] = None
    indiehackers: Optional[BrowserCredentials] = None

    def get_platform(self, platform_name: str) -> Optional[BaseModel]:
        """Get credentials for a specific platform."""
        return getattr(self, platform_name, None)

    def set_platform(self, platform_name: str, credentials: BaseModel) -> None:
        """Set credentials for a specific platform."""
        setattr(self, platform_name, credentials)

    def has_platform(self, platform_name: str) -> bool:
        """Check if credentials exist for a platform."""
        return getattr(self, platform_name, None) is not None

    def configured_platforms(self) -> list[str]:
        """List all platforms with configured credentials."""
        return [
            field_name
            for field_name in self.model_fields
            if getattr(self, field_name) is not None
        ]

    def to_serializable_dict(self) -> dict:
        """Convert to a dict safe for JSON serialization (exposing secret values).

        This method is ONLY used internally by EncryptedCredentialStore.save()
        to serialize credentials before Fernet encryption. The output should
        never be logged, printed, or stored unencrypted.
        """
        data: dict = {}
        for field_name in self.model_fields:
            cred = getattr(self, field_name)
            if cred is not None:
                raw = cred.model_dump()
                for k in raw:
                    val = getattr(cred, k)
                    if isinstance(val, SecretStr):
                        raw[k] = val.get_secret_value()
                data[field_name] = raw
        return data

    @classmethod
    def from_serializable_dict(cls, data: dict) -> "CredentialStore":
        """Create a CredentialStore from a deserialized JSON dict."""
        return cls.model_validate(data)
