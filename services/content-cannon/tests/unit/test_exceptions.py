"""Unit tests for the custom exception hierarchy.

Validates:
- All exception classes inherit from ContentCannonError
- Each exception has the correct exit_code
- Exception messages are formatted correctly
- Platform/provider prefix in messages when provided
"""

import pytest

from content_cannon.exceptions import (
    AdapterError,
    AuthError,
    CampaignError,
    ConfigError,
    ContentCannonError,
    EncryptionError,
    InputError,
    LLMError,
    PublishError,
)


class TestContentCannonError:
    """Tests for the base ContentCannonError."""

    def test_message(self):
        """Should store message and exit_code."""
        err = ContentCannonError("Something failed")
        assert str(err) == "Something failed"
        assert err.exit_code == 1

    def test_custom_exit_code(self):
        """Should accept custom exit_code."""
        err = ContentCannonError("Custom exit", exit_code=42)
        assert err.exit_code == 42

    def test_inherits_from_exception(self):
        """Should be a subclass of Exception."""
        assert issubclass(ContentCannonError, Exception)


class TestConfigError:
    """Tests for ConfigError."""

    def test_exit_code(self):
        """ConfigError should have exit_code 3."""
        err = ConfigError("Invalid config")
        assert err.exit_code == 3
        assert str(err) == "Invalid config"

    def test_inherits_from_base(self):
        """Should be a subclass of ContentCannonError."""
        assert issubclass(ConfigError, ContentCannonError)


class TestAuthError:
    """Tests for AuthError."""

    def test_exit_code(self):
        """AuthError should have exit_code 3."""
        err = AuthError("Auth failed")
        assert err.exit_code == 3

    def test_platform_prefix(self):
        """AuthError with platform should prefix the message."""
        err = AuthError("Token expired", platform="reddit")
        assert str(err) == "[reddit] Token expired"
        assert err.platform == "reddit"

    def test_no_platform(self):
        """AuthError without platform should not have prefix."""
        err = AuthError("General auth error")
        assert str(err) == "General auth error"
        assert err.platform is None


class TestPublishError:
    """Tests for PublishError."""

    def test_exit_code(self):
        """PublishError should have exit_code 2."""
        err = PublishError("Publish failed")
        assert err.exit_code == 2

    def test_platform_prefix(self):
        """PublishError with platform should prefix the message."""
        err = PublishError("Rate limited", platform="twitter")
        assert str(err) == "[twitter] Rate limited"
        assert err.platform == "twitter"

    def test_retryable_flag(self):
        """PublishError should track retryable flag."""
        err = PublishError("Timeout", retryable=True)
        assert err.retryable is True

        err2 = PublishError("Not found", retryable=False)
        assert err2.retryable is False

    def test_error_code(self):
        """PublishError should store error_code."""
        err = PublishError("Rate limited", error_code="RATE_LIMIT")
        assert err.error_code == "RATE_LIMIT"


class TestLLMError:
    """Tests for LLMError."""

    def test_exit_code(self):
        """LLMError should have exit_code 5."""
        err = LLMError("LLM unavailable")
        assert err.exit_code == 5

    def test_provider_prefix(self):
        """LLMError with provider should prefix the message."""
        err = LLMError("Model not found", provider="ollama")
        assert str(err) == "[ollama] Model not found"
        assert err.provider == "ollama"

    def test_no_provider(self):
        """LLMError without provider should not have prefix."""
        err = LLMError("General LLM error")
        assert str(err) == "General LLM error"
        assert err.provider is None


class TestAdapterError:
    """Tests for AdapterError."""

    def test_exit_code(self):
        """AdapterError should have exit_code 2."""
        err = AdapterError("Adapter init failed")
        assert err.exit_code == 2

    def test_adapter_prefix(self):
        """AdapterError with adapter name should prefix the message."""
        err = AdapterError("Invalid config", adapter="reddit")
        assert str(err) == "[reddit] Invalid config"
        assert err.adapter == "reddit"

    def test_no_adapter(self):
        """AdapterError without adapter should not have prefix."""
        err = AdapterError("General adapter error")
        assert str(err) == "General adapter error"
        assert err.adapter is None


class TestInputError:
    """Tests for InputError."""

    def test_exit_code(self):
        """InputError should have exit_code 4."""
        err = InputError("Invalid input")
        assert err.exit_code == 4
        assert str(err) == "Invalid input"


class TestCampaignError:
    """Tests for CampaignError."""

    def test_exit_code(self):
        """CampaignError should have exit_code 1."""
        err = CampaignError("Campaign not found")
        assert err.exit_code == 1
        assert str(err) == "Campaign not found"


class TestEncryptionError:
    """Tests for EncryptionError."""

    def test_exit_code(self):
        """EncryptionError should have exit_code 3."""
        err = EncryptionError("Decryption failed")
        assert err.exit_code == 3
        assert str(err) == "Decryption failed"
