"""Unit tests for auth fields definitions.

Validates:
- All 10 platforms have credential field definitions
- Each platform has correct auth_type
- Required fields are marked correctly
- Secret fields are marked correctly
"""

import pytest

from content_cannon.auth.fields import (
    CredentialFieldInfo,
    PlatformCredentialInfo,
    PLATFORM_CREDENTIAL_FIELDS,
)
from content_cannon.constants import PLATFORM_NAMES


class TestPlatformCredentialFields:
    """Tests for the PLATFORM_CREDENTIAL_FIELDS constant."""

    def test_all_10_platforms_defined(self):
        """All 10 platforms should have credential field definitions."""
        assert set(PLATFORM_CREDENTIAL_FIELDS.keys()) == set(PLATFORM_NAMES)

    def test_each_platform_has_fields(self):
        """Each platform should have at least one field."""
        for name, info in PLATFORM_CREDENTIAL_FIELDS.items():
            assert len(info.fields) >= 1, f"{name} has no fields"

    def test_each_platform_has_display_name(self):
        """Each platform should have a display name."""
        for name, info in PLATFORM_CREDENTIAL_FIELDS.items():
            assert info.display_name, f"{name} missing display_name"

    def test_each_platform_has_docs_url(self):
        """Each platform should have a docs URL."""
        for name, info in PLATFORM_CREDENTIAL_FIELDS.items():
            assert info.docs_url.startswith("http"), f"{name} missing valid docs_url"

    def test_each_platform_has_auth_type(self):
        """Each platform should have a valid auth_type."""
        valid_types = {"oauth", "api_key", "token", "session"}
        for name, info in PLATFORM_CREDENTIAL_FIELDS.items():
            assert info.auth_type in valid_types, f"{name} has invalid auth_type: {info.auth_type}"


class TestRedditCredentialFields:
    """Tests for Reddit credential field definitions."""

    def test_reddit_has_four_fields(self):
        """Reddit should require 4 fields: client_id, client_secret, username, password."""
        reddit = PLATFORM_CREDENTIAL_FIELDS["reddit"]
        field_names = [f.name for f in reddit.fields]
        assert set(field_names) == {"client_id", "client_secret", "username", "password"}

    def test_reddit_auth_type(self):
        """Reddit should use OAuth auth type."""
        assert PLATFORM_CREDENTIAL_FIELDS["reddit"].auth_type == "oauth"

    def test_reddit_username_not_secret(self):
        """Reddit username should not be marked as secret."""
        reddit = PLATFORM_CREDENTIAL_FIELDS["reddit"]
        username_field = next(f for f in reddit.fields if f.name == "username")
        assert username_field.secret is False

    def test_reddit_password_is_secret(self):
        """Reddit password should be marked as secret."""
        reddit = PLATFORM_CREDENTIAL_FIELDS["reddit"]
        password_field = next(f for f in reddit.fields if f.name == "password")
        assert password_field.secret is True


class TestBrowserPlatformFields:
    """Tests for browser-based platform credential definitions."""

    def test_hn_uses_session_auth(self):
        """Hacker News should use session auth type."""
        assert PLATFORM_CREDENTIAL_FIELDS["hn"].auth_type == "session"

    def test_browser_platforms_have_password(self):
        """All browser platforms should have a password field."""
        browser_platforms = ["hn", "producthunt", "lobsters", "indiehackers"]
        for name in browser_platforms:
            fields = PLATFORM_CREDENTIAL_FIELDS[name]
            field_names = [f.name for f in fields.fields]
            assert "password" in field_names, f"{name} missing password field"


class TestCredentialFieldInfo:
    """Tests for the CredentialFieldInfo dataclass."""

    def test_defaults(self):
        """Default values should be secret=True, required=True."""
        field = CredentialFieldInfo(name="token", description="API token")
        assert field.secret is True
        assert field.required is True

    def test_non_secret_field(self):
        """Non-secret fields should have secret=False."""
        field = CredentialFieldInfo(name="username", description="Username", secret=False)
        assert field.secret is False

    def test_optional_field(self):
        """Optional fields should have required=False."""
        field = CredentialFieldInfo(name="email", description="Email", required=False)
        assert field.required is False
