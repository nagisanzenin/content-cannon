"""Unit tests for adapter base classes.

Validates:
- APIAdapter._sanitize_error redacts credentials in error messages
- APIAdapter._sanitize_error truncates long messages
- BaseAdapter.get_culture_profile_path returns expected path
- BrowserAdapter._cleanup handles None state gracefully
"""

import pytest

from content_cannon.adapters.base import APIAdapter, BaseAdapter, BrowserAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class TestAPIAdapterSanitizeError:
    """Tests for APIAdapter._sanitize_error method."""

    def test_redacts_api_key_pattern(self):
        """Should redact api_key=VALUE patterns."""
        text = "Error: api_key=sk-12345abc unauthorized"
        result = APIAdapter._sanitize_error(text)
        assert "sk-12345abc" not in result
        assert "[REDACTED]" in result

    def test_redacts_token_pattern(self):
        """Should redact token=VALUE patterns."""
        text = "Error: token=eyJhbGciOiJIUzI1NiJ9 expired"
        result = APIAdapter._sanitize_error(text)
        assert "eyJhbGciOiJIUzI1NiJ9" not in result
        assert "[REDACTED]" in result

    def test_redacts_secret_pattern(self):
        """Should redact secret=VALUE patterns."""
        text = "Error: secret=mysupersecret123 invalid"
        result = APIAdapter._sanitize_error(text)
        assert "mysupersecret123" not in result
        assert "[REDACTED]" in result

    def test_redacts_password_pattern(self):
        """Should redact password=VALUE patterns."""
        text = "Error: password=hunter2 wrong"
        result = APIAdapter._sanitize_error(text)
        assert "hunter2" not in result
        assert "[REDACTED]" in result

    def test_redacts_bearer_pattern(self):
        """Should redact bearer token patterns."""
        text = "Error: authorization: Bearer abc123def unauthorized"
        result = APIAdapter._sanitize_error(text)
        assert "abc123def" not in result

    def test_truncates_long_messages(self):
        """Should truncate messages longer than 500 chars."""
        text = "A" * 600
        result = APIAdapter._sanitize_error(text)
        assert len(result) < 600
        assert "(truncated)" in result

    def test_preserves_short_messages(self):
        """Should not modify short messages without sensitive data."""
        text = "HTTP 404: Not Found"
        result = APIAdapter._sanitize_error(text)
        assert result == "HTTP 404: Not Found"

    def test_case_insensitive_redaction(self):
        """Should redact regardless of case."""
        text = "Error: API_KEY=mysecret123"
        result = APIAdapter._sanitize_error(text)
        assert "mysecret123" not in result


class TestBaseAdapterCultureProfilePath:
    """Tests for BaseAdapter.get_culture_profile_path."""

    def test_returns_expected_path(self):
        """Should return culture_profiles/{platform_name}.yaml."""

        class TestAdapter(BaseAdapter):
            platform_name = "test_platform"
            platform_type = "api"

            async def authenticate(self, credentials):
                pass

            async def validate_credentials(self):
                return True

            async def publish(self, content):
                pass

            def preview(self, content):
                return ""

        adapter = TestAdapter()
        assert adapter.get_culture_profile_path() == "culture_profiles/test_platform.yaml"


class TestBrowserAdapterCleanup:
    """Tests for BrowserAdapter._cleanup method."""

    @pytest.mark.asyncio
    async def test_cleanup_with_none_state(self):
        """Cleanup should handle None browser and context gracefully."""

        class TestBrowser(BrowserAdapter):
            platform_name = "test"
            display_name = "Test"

            async def authenticate(self, credentials):
                pass

            async def validate_credentials(self):
                return True

            async def publish(self, content):
                pass

            def preview(self, content):
                return ""

        adapter = TestBrowser()
        adapter._browser = None
        adapter._context = None

        # Should not raise
        await adapter._cleanup()

        assert adapter._browser is None
        assert adapter._context is None

    @pytest.mark.asyncio
    async def test_cleanup_closes_context_and_browser(self):
        """Cleanup should close both context and browser."""
        from unittest.mock import AsyncMock

        class TestBrowser(BrowserAdapter):
            platform_name = "test"
            display_name = "Test"

            async def authenticate(self, credentials):
                pass

            async def validate_credentials(self):
                return True

            async def publish(self, content):
                pass

            def preview(self, content):
                return ""

        adapter = TestBrowser()
        mock_context = AsyncMock()
        mock_browser = AsyncMock()
        adapter._context = mock_context
        adapter._browser = mock_browser

        await adapter._cleanup()

        mock_context.close.assert_called_once()
        mock_browser.close.assert_called_once()
        assert adapter._context is None
        assert adapter._browser is None

    @pytest.mark.asyncio
    async def test_cleanup_handles_close_exception(self):
        """Cleanup should handle exceptions during close."""
        from unittest.mock import AsyncMock

        class TestBrowser(BrowserAdapter):
            platform_name = "test"
            display_name = "Test"

            async def authenticate(self, credentials):
                pass

            async def validate_credentials(self):
                return True

            async def publish(self, content):
                pass

            def preview(self, content):
                return ""

        adapter = TestBrowser()
        mock_context = AsyncMock()
        mock_context.close.side_effect = RuntimeError("Close failed")
        mock_browser = AsyncMock()
        mock_browser.close.side_effect = RuntimeError("Close failed")
        adapter._context = mock_context
        adapter._browser = mock_browser

        # Should not raise
        await adapter._cleanup()

        assert adapter._context is None
        assert adapter._browser is None
