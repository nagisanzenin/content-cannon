"""Tests for the publishing engine."""

import pytest
from unittest.mock import AsyncMock

from content_cannon.adapters.base import APIAdapter
from content_cannon.core.publisher import Publisher
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class MockAdapter(APIAdapter):
    """Mock adapter for testing."""

    platform_name = "mock"
    display_name = "Mock"

    def __init__(self, success: bool = True, delay: float = 0.0) -> None:
        self._success = success
        self.delay_seconds = delay

    async def authenticate(self, credentials: dict) -> None:
        pass

    async def validate_credentials(self) -> bool:
        return True

    async def publish(self, content: GeneratedContent) -> PublishResult:
        if self._success:
            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url="https://mock.com/post/123",
            )
        else:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Mock failure",
                retryable=True,
            )

    def preview(self, content: GeneratedContent) -> str:
        return f"Mock preview: {content.body[:100]}"


def _make_content(platform: str = "mock") -> GeneratedContent:
    return GeneratedContent(
        platform_name=platform,
        body="Test content",
        llm_provider="mock",
        llm_model="mock-model",
    )


class TestPublisher:
    @pytest.mark.asyncio
    async def test_publish_single_success(self) -> None:
        publisher = Publisher()
        adapter = MockAdapter(success=True)
        content = _make_content()

        results = await publisher.publish_all([adapter], {"mock": content})

        assert len(results) == 1
        assert results[0].success is True

    @pytest.mark.asyncio
    async def test_publish_single_failure(self) -> None:
        publisher = Publisher()
        adapter = MockAdapter(success=False)
        content = _make_content()

        results = await publisher.publish_all([adapter], {"mock": content})

        assert len(results) == 1
        assert results[0].success is False
        assert results[0].error_message == "Mock failure"

    @pytest.mark.asyncio
    async def test_publish_parallel(self) -> None:
        publisher = Publisher(parallel=True)

        adapter1 = MockAdapter(success=True)
        adapter1.platform_name = "mock1"
        adapter2 = MockAdapter(success=True)
        adapter2.platform_name = "mock2"

        contents = {
            "mock1": _make_content("mock1"),
            "mock2": _make_content("mock2"),
        }

        results = await publisher.publish_all([adapter1, adapter2], contents)

        assert len(results) == 2
        assert all(r.success for r in results)

    @pytest.mark.asyncio
    async def test_publish_sequential(self) -> None:
        publisher = Publisher(parallel=False)
        adapter = MockAdapter(success=True)
        content = _make_content()

        results = await publisher.publish_all([adapter], {"mock": content})

        assert len(results) == 1
        assert results[0].success is True

    @pytest.mark.asyncio
    async def test_publish_handles_exception(self) -> None:
        publisher = Publisher()

        class FailingAdapter(MockAdapter):
            async def publish(self, content: GeneratedContent) -> PublishResult:
                raise RuntimeError("Unexpected error")

        adapter = FailingAdapter()
        content = _make_content()

        results = await publisher.publish_all([adapter], {"mock": content})

        assert len(results) == 1
        assert results[0].success is False
        assert "Unexpected error" in (results[0].error_message or "")

    @pytest.mark.asyncio
    async def test_publish_empty(self) -> None:
        publisher = Publisher()
        results = await publisher.publish_all([], {})
        assert len(results) == 0
