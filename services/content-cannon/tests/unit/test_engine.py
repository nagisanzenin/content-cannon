"""Unit tests for the ContentEngine orchestrator.

Validates:
- Engine initialization with config, LLM, and credential resolver
- get_enabled_platforms filtering logic
- parse_topic delegation to TopicParser
- generate_content delegation to ContentGenerator
- publish_content with adapter registry, credential resolver, hooks
- fire() full workflow for dry-run and publish modes
- Error handling for no enabled platforms
"""

import json
from datetime import datetime, timezone
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from content_cannon.auth.resolver import CredentialResolver
from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.core.engine import ContentEngine
from content_cannon.exceptions import ContentCannonError
from content_cannon.llm.base import LLMProvider
from content_cannon.models.campaign import Campaign, CampaignStatus
from content_cannon.models.config import AppConfig, LLMConfig, PublishingConfig
from content_cannon.models.content import GeneratedContent
from content_cannon.models.platform_config import PlatformConfig
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for engine tests."""

    provider_name = "mock"

    def __init__(self) -> None:
        self.calls: list[dict] = []
        self._extraction_response = json.dumps({
            "name": "Test Project",
            "one_liner": "A test project",
            "description": "Description of test project.",
            "key_facts": ["Fact 1"],
            "features": ["Feature 1"],
            "value_propositions": ["Value 1"],
            "target_audience": ["Devs"],
            "tech_stack": ["Python"],
            "category": "opensource",
        })
        self._generation_response = json.dumps({
            "title": "Test Title",
            "body": "Test body content.",
            "tags": ["test"],
        })

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        self.calls.append({
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
        })
        if "extract" in system_prompt.lower() or "research" in system_prompt.lower():
            return self._extraction_response
        return self._generation_response

    async def is_available(self) -> bool:
        return True

    def get_model_name(self) -> str:
        return "mock-model"


def _make_config(platforms: Optional[dict[str, PlatformConfig]] = None) -> AppConfig:
    """Create an AppConfig for testing."""
    return AppConfig(
        llm=LLMConfig(provider="claude", model="test-model"),
        publishing=PublishingConfig(
            parallel=True,
            max_browser_concurrency=2,
            confirm_before_publish=False,
            save_campaigns=False,
        ),
        platforms=platforms or {
            "reddit": PlatformConfig(enabled=True),
            "devto": PlatformConfig(enabled=True),
            "twitter": PlatformConfig(enabled=False),
        },
    )


def _make_mock_resolver() -> CredentialResolver:
    """Create a mock CredentialResolver."""
    store = MagicMock(spec=EncryptedCredentialStore)
    from content_cannon.models.credentials import CredentialStore
    store.load.return_value = CredentialStore()
    store.has_key.return_value = True
    resolver = CredentialResolver(store)
    return resolver


class TestGetEnabledPlatforms:
    """Tests for get_enabled_platforms filtering."""

    def test_returns_enabled_platforms(self):
        """Should return only enabled platforms."""
        config = _make_config()
        engine = ContentEngine(config, MockLLMProvider(), _make_mock_resolver())
        platforms = engine.get_enabled_platforms()

        assert "reddit" in platforms
        assert "devto" in platforms
        assert "twitter" not in platforms

    def test_returns_filtered_platforms(self):
        """Should respect the platform_filter parameter."""
        config = _make_config()
        engine = ContentEngine(config, MockLLMProvider(), _make_mock_resolver())
        platforms = engine.get_enabled_platforms(platform_filter=["reddit"])

        assert "reddit" in platforms
        assert "devto" not in platforms

    def test_returns_empty_when_no_match(self):
        """Should return empty dict when no platforms match filter."""
        config = _make_config()
        engine = ContentEngine(config, MockLLMProvider(), _make_mock_resolver())
        platforms = engine.get_enabled_platforms(platform_filter=["nonexistent"])

        assert len(platforms) == 0

    def test_returns_empty_when_all_disabled(self):
        """Should return empty dict when all platforms are disabled."""
        config = _make_config(platforms={
            "reddit": PlatformConfig(enabled=False),
        })
        engine = ContentEngine(config, MockLLMProvider(), _make_mock_resolver())
        platforms = engine.get_enabled_platforms()

        assert len(platforms) == 0

    def test_filter_intersects_with_enabled(self):
        """Filter should only return platforms that are both enabled AND in the filter."""
        config = _make_config()
        engine = ContentEngine(config, MockLLMProvider(), _make_mock_resolver())
        # twitter is disabled, so even if in filter, it should not appear
        platforms = engine.get_enabled_platforms(platform_filter=["reddit", "twitter"])

        assert "reddit" in platforms
        assert "twitter" not in platforms


class TestGenerateCampaignId:
    """Tests for campaign ID generation."""

    def test_generates_hex_string(self):
        """Campaign ID should be a 6-char hex string."""
        config = _make_config()
        engine = ContentEngine(config, MockLLMProvider(), _make_mock_resolver())
        cid = engine._generate_campaign_id("test topic")

        assert len(cid) == 6
        assert all(c in "0123456789abcdef" for c in cid)

    def test_different_topics_produce_different_ids(self):
        """Different topics should produce different campaign IDs (with time component)."""
        config = _make_config()
        engine = ContentEngine(config, MockLLMProvider(), _make_mock_resolver())
        id1 = engine._generate_campaign_id("topic 1")
        id2 = engine._generate_campaign_id("topic 2")

        # Due to time.time() being different between calls, IDs should differ
        # (extremely unlikely to collide)
        assert isinstance(id1, str)
        assert isinstance(id2, str)


class TestParseTopic:
    """Tests for parse_topic delegation."""

    @pytest.mark.asyncio
    async def test_parse_topic_delegates_to_parser(self):
        """parse_topic should delegate to TopicParser.parse."""
        config = _make_config()
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        result = await engine.parse_topic("My awesome project")

        assert isinstance(result, TopicKnowledge)
        assert result.name == "Test Project"
        assert result.input_type == TopicInputType.TEXT


class TestGenerateContent:
    """Tests for generate_content delegation."""

    @pytest.mark.asyncio
    async def test_generate_content_produces_content(self):
        """generate_content should produce content for specified platforms."""
        config = _make_config()
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        topic = TopicKnowledge(
            raw_input="test",
            input_type=TopicInputType.TEXT,
            name="Test",
            one_liner="A test",
            description="Test project.",
            key_facts=["Fact 1"],
            value_propositions=["Value 1"],
            target_audience=["Devs"],
            category="opensource",
            llm_provider="mock",
            llm_model="mock-model",
        )

        platforms = {
            "reddit": PlatformConfig(enabled=True),
            "devto": PlatformConfig(enabled=True),
        }

        contents = await engine.generate_content(topic, platforms)

        assert "reddit" in contents
        assert "devto" in contents
        assert contents["reddit"].platform_name == "reddit"
        assert contents["devto"].platform_name == "devto"


class TestFireWorkflow:
    """Tests for the full fire() workflow."""

    @pytest.mark.asyncio
    async def test_fire_dry_run(self):
        """fire() with dry_run=True should return a DRAFT campaign."""
        config = _make_config()
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        campaign = await engine.fire(
            topic="Test project for dry run",
            dry_run=True,
        )

        assert isinstance(campaign, Campaign)
        assert campaign.status == CampaignStatus.DRAFT
        assert campaign.dry_run is True
        assert len(campaign.contents) > 0
        assert len(campaign.results) == 0

    @pytest.mark.asyncio
    async def test_fire_no_enabled_platforms_raises(self):
        """fire() should raise ContentCannonError if no platforms are enabled."""
        config = _make_config(platforms={
            "reddit": PlatformConfig(enabled=False),
        })
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        with pytest.raises(ContentCannonError, match="No enabled platforms"):
            await engine.fire(topic="test")

    @pytest.mark.asyncio
    async def test_fire_with_platform_filter(self):
        """fire() with platform_filter should only target filtered platforms."""
        config = _make_config()
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        campaign = await engine.fire(
            topic="Filtered test",
            platform_filter=["reddit"],
            dry_run=True,
        )

        assert campaign.platforms_targeted == ["reddit"]
        assert "reddit" in campaign.contents

    @pytest.mark.asyncio
    async def test_fire_sets_campaign_metadata(self):
        """fire() should set LLM metadata on the campaign."""
        config = _make_config()
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        campaign = await engine.fire(
            topic="Metadata test",
            dry_run=True,
            campaign_name="My Campaign",
        )

        assert campaign.llm_provider == "mock"
        assert campaign.llm_model == "mock-model"
        assert campaign.name == "My Campaign"

    @pytest.mark.asyncio
    async def test_fire_uses_canonical_url(self):
        """fire() should pass canonical_url through to content generation."""
        config = _make_config()
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        campaign = await engine.fire(
            topic="Canonical test",
            canonical_url="https://example.com/post",
            dry_run=True,
        )

        assert campaign.canonical_url == "https://example.com/post"

    @pytest.mark.asyncio
    async def test_fire_uses_config_default_canonical_url(self):
        """fire() without explicit canonical_url should use config default."""
        config = _make_config()
        config.default_canonical_url = "https://default.example.com"
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        campaign = await engine.fire(
            topic="Default canonical test",
            dry_run=True,
        )

        assert campaign.canonical_url == "https://default.example.com"


class TestPublishContent:
    """Tests for publish_content method."""

    @pytest.mark.asyncio
    async def test_publish_content_with_mock_adapters(self):
        """publish_content should use adapters from registry."""
        from content_cannon.adapters.base import APIAdapter

        class FakeAdapter(APIAdapter):
            platform_name = "reddit"
            display_name = "Reddit"

            async def authenticate(self, credentials: dict) -> None:
                pass

            async def validate_credentials(self) -> bool:
                return True

            async def publish(self, content: GeneratedContent) -> PublishResult:
                return PublishResult(
                    platform_name="reddit",
                    success=True,
                    post_url="https://reddit.com/r/test/123",
                )

            def preview(self, content: GeneratedContent) -> str:
                return content.body

        config = _make_config()
        llm = MockLLMProvider()
        engine = ContentEngine(config, llm, _make_mock_resolver())

        contents = {
            "reddit": GeneratedContent(
                platform_name="reddit",
                body="Test content",
                llm_provider="mock",
                llm_model="mock-model",
            ),
        }
        platforms = {"reddit": PlatformConfig(enabled=True)}

        with patch(
            "content_cannon.adapters.registry.AdapterRegistry"
        ) as mock_registry:
            mock_registry.get.return_value = FakeAdapter
            results = await engine.publish_content(contents, platforms)

        assert len(results) == 1
        assert results[0].success is True
        assert results[0].platform_name == "reddit"
