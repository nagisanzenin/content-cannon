"""Tests for adapter registry."""

import pytest

from content_cannon.adapters.base import APIAdapter
from content_cannon.adapters.registry import AdapterRegistry
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class FakeAdapter(APIAdapter):
    platform_name = "fake"
    display_name = "Fake"

    async def authenticate(self, credentials: dict) -> None:
        pass

    async def validate_credentials(self) -> bool:
        return True

    async def publish(self, content: GeneratedContent) -> PublishResult:
        return PublishResult(platform_name="fake", success=True)

    def preview(self, content: GeneratedContent) -> str:
        return "preview"


class TestAdapterRegistry:
    def setup_method(self) -> None:
        AdapterRegistry.reset()

    def test_register_adapter(self) -> None:
        AdapterRegistry.register(FakeAdapter)
        assert AdapterRegistry.get("fake") is FakeAdapter

    def test_get_nonexistent(self) -> None:
        with pytest.raises(KeyError):
            AdapterRegistry.get("nonexistent_platform_xyz")

    def test_get_or_none(self) -> None:
        assert AdapterRegistry.get_or_none("nonexistent_platform_xyz") is None

    def test_all_returns_dict(self) -> None:
        AdapterRegistry.register(FakeAdapter)
        all_adapters = AdapterRegistry.all()
        assert isinstance(all_adapters, dict)
        assert "fake" in all_adapters

    def test_discover_builtin(self) -> None:
        AdapterRegistry.discover_builtin()
        all_adapters = AdapterRegistry.all()
        # Should find at least some built-in adapters
        assert len(all_adapters) > 0
