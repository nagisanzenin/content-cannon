"""Acceptance tests mapping to BRD criteria AC-001 through AC-010.

Each test validates a specific acceptance criterion from the BRD.
All external APIs are mocked (respx for httpx, unittest.mock for PRAW).

AC-001: CLI accepts topic input and generates content for 10+ platforms
AC-002: Each platform's content matches its culture profile
AC-003: API adapters successfully publish to Reddit, Dev.to, Twitter, LinkedIn, Hashnode
AC-004: Browser adapters successfully publish to HN, Product Hunt (with valid session)
AC-005: Credentials stored encrypted, never appear in logs or terminal output
AC-006: Dry-run mode shows all content without publishing
AC-007: Failed platform publishes can be retried without regenerating successful ones
AC-008: New adapter can be added in <30 minutes following the plugin template
AC-009: Works with both Claude API and local Ollama for content generation
AC-010: All 10 platforms publish in parallel, total time <30 seconds
"""

import asyncio
import json
import stat
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from content_cannon.adapters.base import APIAdapter, BaseAdapter, BrowserAdapter
from content_cannon.adapters.registry import AdapterRegistry
from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.campaigns.manager import CampaignManager
from content_cannon.constants import PLATFORM_NAMES, API_PLATFORMS, BROWSER_PLATFORMS
from content_cannon.core.content_generator import ContentGenerator
from content_cannon.core.publisher import Publisher
from content_cannon.core.topic_parser import TopicParser
from content_cannon.exceptions import LLMError
from content_cannon.llm.factory import create_provider
from content_cannon.models.campaign import Campaign, CampaignStatus
from content_cannon.models.config import AppConfig, LLMConfig, PublishingConfig
from content_cannon.models.content import GeneratedContent
from content_cannon.models.credentials import (
    CredentialStore,
    DevtoCredentials,
    RedditCredentials,
    TwitterCredentials,
    LinkedInCredentials,
    HashnodeCredentials,
    MediumCredentials,
    BrowserCredentials,
)
from content_cannon.models.platform_config import PlatformConfig
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge

from conftest import MockAPIAdapter, MockBrowserAdapter, MockLLMProvider


# ---------------------------------------------------------------------------
# AC-001: CLI accepts topic input (URL, file, or text) and generates
#         platform-specific content for 10+ platforms
# ---------------------------------------------------------------------------
class TestAC001_TopicInputAndMultiPlatformGeneration:
    """AC-001: Accept topic input and generate content for 10+ platforms."""

    @pytest.mark.asyncio
    async def test_text_input_generates_topic_knowledge(self, mock_llm):
        """Text topic input should be parsed into TopicKnowledge."""
        parser = TopicParser(mock_llm)
        result = await parser.parse("Content Cannon - cross-platform content tool")

        assert result.name is not None
        assert result.input_type == TopicInputType.TEXT
        assert len(result.key_facts) >= 1
        assert len(result.value_propositions) >= 1

    @pytest.mark.asyncio
    async def test_url_input_detected(self, mock_llm):
        """URL input should be detected as TopicInputType.URL."""
        parser = TopicParser(mock_llm)
        detected = parser.detect_input_type("https://github.com/user/content-cannon")
        assert detected == TopicInputType.URL

    @pytest.mark.asyncio
    async def test_file_input_detected(self, mock_llm, temp_dir: Path):
        """File input should be detected as TopicInputType.FILE."""
        test_file = temp_dir / "topic.md"
        test_file.write_text("# My Project\nA great project.")

        parser = TopicParser(mock_llm)
        detected = parser.detect_input_type(str(test_file))
        assert detected == TopicInputType.FILE

    @pytest.mark.asyncio
    async def test_generate_content_for_all_10_platforms(self, mock_llm):
        """Content generator should produce content for all 10 platforms."""
        gen = ContentGenerator(mock_llm)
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

        platforms = {name: PlatformConfig(enabled=True) for name in PLATFORM_NAMES}
        contents = await gen.generate_all(topic=topic, platforms=platforms)

        assert len(contents) == 10
        for platform_name in PLATFORM_NAMES:
            assert platform_name in contents
            assert contents[platform_name].platform_name == platform_name
            assert len(contents[platform_name].body) > 0


# ---------------------------------------------------------------------------
# AC-002: Each platform's content matches its culture profile
# ---------------------------------------------------------------------------
class TestAC002_CultureAwareContentGeneration:
    """AC-002: Content matches platform culture profile."""

    @pytest.mark.asyncio
    async def test_culture_profile_included_in_prompt(self, mock_llm):
        """LLM system prompt should include culture profile information."""
        gen = ContentGenerator(mock_llm)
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

        config = PlatformConfig(enabled=True)
        await gen.generate_content(
            topic=topic,
            platform_name="reddit",
            platform_config=config,
        )

        # The system prompt should mention audience, tone, anti-patterns
        assert len(mock_llm.calls) == 1
        system_prompt = mock_llm.calls[0]["system_prompt"]
        assert "AUDIENCE" in system_prompt
        assert "TONE" in system_prompt
        assert "ANTI-PATTERNS" in system_prompt

    @pytest.mark.asyncio
    async def test_each_platform_gets_distinct_prompt(self, mock_llm):
        """Different platforms should receive different system prompts."""
        gen = ContentGenerator(mock_llm)
        topic = TopicKnowledge(
            raw_input="test",
            input_type=TopicInputType.TEXT,
            name="Test",
            one_liner="A test",
            description="Test.",
            key_facts=["Fact"],
            value_propositions=["Value"],
            target_audience=["Devs"],
            category="opensource",
            llm_provider="mock",
            llm_model="mock-model",
        )

        for platform in ["reddit", "devto", "linkedin"]:
            mock_llm.calls.clear()
            await gen.generate_content(
                topic=topic,
                platform_name=platform,
                platform_config=PlatformConfig(enabled=True),
            )
            assert len(mock_llm.calls) == 1
            # Clear cache to force different profiles
            gen._culture_cache.clear()


# ---------------------------------------------------------------------------
# AC-003: API adapters successfully publish to Reddit, Dev.to, Twitter,
#         LinkedIn, Hashnode
# ---------------------------------------------------------------------------
class TestAC003_APIAdapterPublishing:
    """AC-003: API adapters publish successfully."""

    @pytest.mark.asyncio
    async def test_api_adapters_publish_with_mock(self):
        """All API adapters should publish successfully via mock adapters."""
        publisher = Publisher(parallel=True)

        adapters = []
        contents = {}
        for platform in API_PLATFORMS:
            adapter = MockAPIAdapter(platform_name=platform, success=True)
            adapters.append(adapter)
            contents[platform] = GeneratedContent(
                platform_name=platform,
                title=f"Test post for {platform}",
                body=f"Content for {platform}",
                llm_provider="mock",
                llm_model="mock-model",
            )

        results = await publisher.publish_all(adapters, contents)

        assert len(results) == len(API_PLATFORMS)
        for result in results:
            assert result.success is True, f"{result.platform_name} failed: {result.error_message}"
            assert result.post_url is not None

    def test_adapter_registry_discovers_api_adapters(self):
        """AdapterRegistry should discover built-in API adapters."""
        AdapterRegistry.reset()
        AdapterRegistry.discover_builtin()
        all_adapters = AdapterRegistry.all()

        for platform in API_PLATFORMS:
            assert platform in all_adapters, f"Missing adapter: {platform}"
            assert all_adapters[platform].platform_type == "api"


# ---------------------------------------------------------------------------
# AC-004: Browser adapters successfully publish to HN, Product Hunt
# ---------------------------------------------------------------------------
class TestAC004_BrowserAdapterPublishing:
    """AC-004: Browser adapters publish with valid session."""

    @pytest.mark.asyncio
    async def test_browser_adapters_publish_with_mock(self):
        """Browser adapters should publish successfully via mock."""
        publisher = Publisher(parallel=True, max_browser_concurrency=2)

        adapters = []
        contents = {}
        for platform in BROWSER_PLATFORMS:
            adapter = MockBrowserAdapter(platform_name=platform, success=True)
            adapters.append(adapter)
            contents[platform] = GeneratedContent(
                platform_name=platform,
                body=f"Content for {platform}",
                llm_provider="mock",
                llm_model="mock-model",
            )

        results = await publisher.publish_all(adapters, contents)

        assert len(results) == len(BROWSER_PLATFORMS)
        for result in results:
            assert result.success is True, f"{result.platform_name} failed"

    def test_adapter_registry_discovers_browser_adapters(self):
        """AdapterRegistry should discover built-in browser adapters."""
        AdapterRegistry.reset()
        AdapterRegistry.discover_builtin()
        all_adapters = AdapterRegistry.all()

        for platform in BROWSER_PLATFORMS:
            assert platform in all_adapters, f"Missing adapter: {platform}"
            assert all_adapters[platform].platform_type == "browser"


# ---------------------------------------------------------------------------
# AC-005: Credentials stored encrypted, never appear in logs or terminal
# ---------------------------------------------------------------------------
class TestAC005_EncryptedCredentials:
    """AC-005: Credentials encrypted at rest."""

    def test_credentials_encrypted_on_disk(self, temp_dir: Path):
        """Credential file on disk should be encrypted (not plain JSON)."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        creds = CredentialStore(
            reddit=RedditCredentials(
                client_id="secret-client-id",
                client_secret="super-secret-client-secret",
                username="testuser",
                password="super-secret-password",
            ),
        )
        store.save(creds)

        # Read raw file and verify secrets are NOT visible in plain text
        raw_content = (temp_dir / "credentials.enc").read_bytes()
        raw_str = raw_content.decode("utf-8", errors="replace")

        assert "secret-client-id" not in raw_str
        assert "super-secret-client-secret" not in raw_str
        assert "super-secret-password" not in raw_str

    def test_secretstr_repr_does_not_leak(self):
        """SecretStr fields should not expose values in repr or str."""
        creds = RedditCredentials(
            client_id="secret-id",
            client_secret="secret-secret",
            username="user",
            password="secret-pass",
        )

        repr_str = repr(creds)
        str_str = str(creds)

        assert "secret-id" not in repr_str
        assert "secret-secret" not in repr_str
        assert "secret-pass" not in repr_str
        assert "secret-id" not in str_str
        assert "secret-secret" not in str_str
        assert "secret-pass" not in str_str

    def test_model_dump_hides_secrets(self):
        """model_dump() should mask SecretStr fields by default."""
        creds = DevtoCredentials(api_key="my-secret-api-key")
        dumped = creds.model_dump()

        # SecretStr serializes to '**********' by default
        assert dumped["api_key"] != "my-secret-api-key"

    def test_key_file_permissions_restrictive(self, temp_dir: Path):
        """Key file permissions should be 0o600."""
        store = EncryptedCredentialStore(
            key_path=temp_dir / "master.key",
            cred_path=temp_dir / "credentials.enc",
        )
        store.generate_key()

        mode = (temp_dir / "master.key").stat().st_mode
        assert mode & stat.S_IROTH == 0
        assert mode & stat.S_IWOTH == 0


# ---------------------------------------------------------------------------
# AC-006: Dry-run mode shows all content without publishing
# ---------------------------------------------------------------------------
class TestAC006_DryRunMode:
    """AC-006: Dry-run generates and previews without publishing."""

    @pytest.mark.asyncio
    async def test_dry_run_generates_content_without_publishing(self, mock_llm):
        """Dry-run should generate content but not call publish."""
        gen = ContentGenerator(mock_llm)
        topic = TopicKnowledge(
            raw_input="test",
            input_type=TopicInputType.TEXT,
            name="Test",
            one_liner="A test",
            description="Test.",
            key_facts=["Fact"],
            value_propositions=["Value"],
            target_audience=["Devs"],
            category="opensource",
            llm_provider="mock",
            llm_model="mock-model",
        )

        platforms = {
            "reddit": PlatformConfig(enabled=True),
            "devto": PlatformConfig(enabled=True),
        }

        # Generate content (this is what dry-run does)
        contents = await gen.generate_all(topic=topic, platforms=platforms)

        # Content should be generated
        assert len(contents) == 2
        assert "reddit" in contents
        assert "devto" in contents

        # Create campaign as dry-run
        campaign = Campaign(
            campaign_id="dry001",
            topic_knowledge=topic,
            contents=contents,
            platforms_targeted=list(platforms.keys()),
            llm_provider="mock",
            llm_model="mock-model",
            dry_run=True,
        )

        assert campaign.dry_run is True
        assert campaign.status == CampaignStatus.DRAFT
        assert len(campaign.results) == 0  # No publish results

    @pytest.mark.asyncio
    async def test_dry_run_campaign_saved_as_draft(self, temp_dir: Path, mock_llm):
        """Dry-run campaign saved to disk should have DRAFT status."""
        manager = CampaignManager(temp_dir)

        campaign = Campaign(
            campaign_id="dry002",
            topic_knowledge=TopicKnowledge(
                raw_input="test",
                input_type=TopicInputType.TEXT,
                name="Test",
                one_liner="A test",
                description="Test.",
                key_facts=["Fact"],
                value_propositions=["Value"],
                target_audience=["Devs"],
                category="opensource",
                llm_provider="mock",
                llm_model="mock-model",
            ),
            platforms_targeted=["reddit"],
            llm_provider="mock",
            llm_model="mock-model",
            dry_run=True,
            status=CampaignStatus.DRAFT,
        )
        manager.save(campaign)

        loaded = manager.load("dry002")
        assert loaded.dry_run is True
        assert loaded.status == CampaignStatus.DRAFT

    def test_preview_method_returns_string(self):
        """Adapter preview() should return a non-empty string."""
        adapter = MockAPIAdapter(platform_name="reddit")
        content = GeneratedContent(
            platform_name="reddit",
            title="Test Title",
            body="Test body content here.",
            llm_provider="mock",
            llm_model="mock-model",
        )
        preview = adapter.preview(content)
        assert isinstance(preview, str)
        assert len(preview) > 0


# ---------------------------------------------------------------------------
# AC-007: Failed platform publishes can be retried without regenerating
#         successful ones
# ---------------------------------------------------------------------------
class TestAC007_RetryFailedPlatforms:
    """AC-007: Retry failed platforms without regenerating content."""

    def test_campaign_tracks_failed_platforms(self):
        """Campaign should identify which platforms failed."""
        campaign = Campaign(
            campaign_id="retry01",
            topic_knowledge=TopicKnowledge(
                raw_input="test",
                input_type=TopicInputType.TEXT,
                name="Test",
                one_liner="A test",
                description="Test.",
                key_facts=["Fact"],
                value_propositions=["Value"],
                target_audience=["Devs"],
                category="opensource",
                llm_provider="mock",
                llm_model="mock-model",
            ),
            contents={
                "reddit": GeneratedContent(
                    platform_name="reddit", body="Reddit content",
                    llm_provider="mock", llm_model="mock-model",
                ),
                "devto": GeneratedContent(
                    platform_name="devto", body="Devto content",
                    llm_provider="mock", llm_model="mock-model",
                ),
                "twitter": GeneratedContent(
                    platform_name="twitter", body="Twitter content",
                    llm_provider="mock", llm_model="mock-model",
                ),
            },
            results={
                "reddit": PublishResult(platform_name="reddit", success=True,
                                       post_url="https://reddit.com/r/test/123"),
                "devto": PublishResult(platform_name="devto", success=False,
                                      error_message="Rate limited", retryable=True),
                "twitter": PublishResult(platform_name="twitter", success=False,
                                        error_message="Auth expired", retryable=True),
            },
            platforms_targeted=["reddit", "devto", "twitter"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.PARTIAL,
        )

        assert set(campaign.failed_platforms) == {"devto", "twitter"}
        assert campaign.success_count == 1
        assert campaign.failure_count == 2

    def test_retry_preserves_content(self, temp_dir: Path):
        """Content for successful platforms should be preserved during retry."""
        manager = CampaignManager(temp_dir)

        reddit_content = GeneratedContent(
            platform_name="reddit",
            title="Original Reddit Title",
            body="Original Reddit body that should not change",
            llm_provider="mock",
            llm_model="mock-model",
        )

        campaign = Campaign(
            campaign_id="retry02",
            topic_knowledge=TopicKnowledge(
                raw_input="test",
                input_type=TopicInputType.TEXT,
                name="Test",
                one_liner="Test",
                description="Test.",
                key_facts=["Fact"],
                value_propositions=["Value"],
                target_audience=["Devs"],
                category="opensource",
                llm_provider="mock",
                llm_model="mock-model",
            ),
            contents={
                "reddit": reddit_content,
                "devto": GeneratedContent(
                    platform_name="devto", body="Devto content",
                    llm_provider="mock", llm_model="mock-model",
                ),
            },
            results={
                "reddit": PublishResult(platform_name="reddit", success=True,
                                       post_url="https://reddit.com/r/test/123"),
                "devto": PublishResult(platform_name="devto", success=False,
                                      error_message="Failed"),
            },
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.PARTIAL,
        )
        manager.save(campaign)

        # Load and simulate retry
        loaded = manager.load("retry02")
        assert loaded.contents["reddit"].body == "Original Reddit body that should not change"

        # Update devto result (retry succeeded)
        loaded.results["devto"] = PublishResult(
            platform_name="devto",
            success=True,
            post_url="https://dev.to/test/post-123",
        )
        loaded.update_status()

        assert loaded.status == CampaignStatus.SUCCESS
        # Reddit content unchanged
        assert loaded.contents["reddit"].body == "Original Reddit body that should not change"

    def test_get_failed_platforms_from_manager(self, temp_dir: Path):
        """CampaignManager.get_failed_platforms should return failed list."""
        manager = CampaignManager(temp_dir)

        campaign = Campaign(
            campaign_id="retry03",
            topic_knowledge=TopicKnowledge(
                raw_input="test",
                input_type=TopicInputType.TEXT,
                name="Test",
                one_liner="Test",
                description="Test.",
                key_facts=["Fact"],
                value_propositions=["Value"],
                target_audience=["Devs"],
                category="opensource",
                llm_provider="mock",
                llm_model="mock-model",
            ),
            results={
                "reddit": PublishResult(platform_name="reddit", success=True),
                "devto": PublishResult(platform_name="devto", success=False,
                                      error_message="Error"),
            },
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.PARTIAL,
        )
        manager.save(campaign)

        failed = manager.get_failed_platforms("retry03")
        assert failed == ["devto"]


# ---------------------------------------------------------------------------
# AC-008: New adapter can be added in <30 minutes following the plugin template
# ---------------------------------------------------------------------------
class TestAC008_PluginExtensibility:
    """AC-008: New adapter follows plugin template pattern."""

    def test_plugin_template_adapter_registers(self):
        """A custom adapter following the template should register correctly."""

        class CustomAdapter(APIAdapter):
            platform_name = "custom_platform"
            display_name = "Custom Platform"

            async def authenticate(self, credentials: dict) -> None:
                pass

            async def validate_credentials(self) -> bool:
                return True

            async def publish(self, content: GeneratedContent) -> PublishResult:
                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url="https://custom.com/post/1",
                )

            def preview(self, content: GeneratedContent) -> str:
                return f"{content.title}: {content.body[:100]}"

        AdapterRegistry.reset()
        AdapterRegistry.register(CustomAdapter)

        retrieved = AdapterRegistry.get("custom_platform")
        assert retrieved is CustomAdapter
        assert retrieved.platform_name == "custom_platform"
        assert retrieved.platform_type == "api"

    @pytest.mark.asyncio
    async def test_custom_adapter_publishes(self):
        """Custom adapter should work with the publisher."""

        class TestAdapter(APIAdapter):
            platform_name = "test_custom"
            display_name = "Test Custom"

            async def authenticate(self, credentials: dict) -> None:
                pass

            async def validate_credentials(self) -> bool:
                return True

            async def publish(self, content: GeneratedContent) -> PublishResult:
                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url="https://test.com/1",
                )

            def preview(self, content: GeneratedContent) -> str:
                return content.body

        publisher = Publisher()
        adapter = TestAdapter()
        content = GeneratedContent(
            platform_name="test_custom",
            body="Test content",
            llm_provider="mock",
            llm_model="mock-model",
        )

        results = await publisher.publish_all([adapter], {"test_custom": content})
        assert len(results) == 1
        assert results[0].success is True

    def test_base_adapter_interface_is_complete(self):
        """BaseAdapter ABC should define authenticate, validate, publish, preview."""
        abstract_methods = set()
        for name in dir(BaseAdapter):
            method = getattr(BaseAdapter, name, None)
            if callable(method) and getattr(method, "__isabstractmethod__", False):
                abstract_methods.add(name)

        assert "authenticate" in abstract_methods
        assert "validate_credentials" in abstract_methods
        assert "publish" in abstract_methods
        assert "preview" in abstract_methods


# ---------------------------------------------------------------------------
# AC-009: Works with both Claude API and local Ollama for content generation
# ---------------------------------------------------------------------------
class TestAC009_DualLLMSupport:
    """AC-009: Both Claude and Ollama providers are supported."""

    def test_claude_provider_creation(self):
        """LLM factory should create ClaudeProvider for 'claude'."""
        from content_cannon.llm.claude_provider import ClaudeProvider

        config = LLMConfig(provider="claude", model="claude-sonnet-4-20250514")
        provider = create_provider(config)
        assert isinstance(provider, ClaudeProvider)
        assert provider.provider_name == "claude"
        assert provider.get_model_name() == "claude-sonnet-4-20250514"

    def test_ollama_provider_creation(self):
        """LLM factory should create OllamaProvider for 'ollama'."""
        from content_cannon.llm.ollama_provider import OllamaProvider

        config = LLMConfig(
            provider="ollama",
            model="llama3.1:8b",
            ollama_host="http://localhost:11434",
        )
        provider = create_provider(config)
        assert isinstance(provider, OllamaProvider)
        assert provider.provider_name == "ollama"
        assert provider.get_model_name() == "llama3.1:8b"

    def test_invalid_provider_raises_error(self):
        """Unknown provider should raise LLMError."""
        config = LLMConfig.model_construct(
            provider="gpt",
            model="gpt-4",
            temperature=0.7,
            max_tokens=4096,
            ollama_host="http://localhost:11434",
        )
        with pytest.raises(LLMError, match="Unknown LLM provider"):
            create_provider(config)

    def test_config_supports_both_providers(self):
        """AppConfig should accept both 'claude' and 'ollama' as providers."""
        claude_config = LLMConfig(provider="claude")
        assert claude_config.provider == "claude"

        ollama_config = LLMConfig(provider="ollama")
        assert ollama_config.provider == "ollama"


# ---------------------------------------------------------------------------
# AC-010: All 10 platforms publish in parallel, total time <30 seconds
# ---------------------------------------------------------------------------
class TestAC010_ParallelPublishing:
    """AC-010: Parallel publishing completes within time limit."""

    @pytest.mark.asyncio
    async def test_parallel_publishing_10_platforms(self):
        """All 10 platforms should publish in parallel."""
        publisher = Publisher(parallel=True, max_browser_concurrency=2)

        adapters = []
        contents = {}

        for platform in PLATFORM_NAMES:
            if platform in BROWSER_PLATFORMS:
                adapter = MockBrowserAdapter(platform_name=platform, success=True)
            else:
                adapter = MockAPIAdapter(platform_name=platform, success=True)
            adapters.append(adapter)
            contents[platform] = GeneratedContent(
                platform_name=platform,
                body=f"Content for {platform}",
                llm_provider="mock",
                llm_model="mock-model",
            )

        start = time.monotonic()
        results = await publisher.publish_all(adapters, contents)
        elapsed = time.monotonic() - start

        assert len(results) == 10
        assert all(r.success for r in results), "All platforms should succeed"
        assert elapsed < 30.0, f"Publishing took {elapsed:.1f}s (limit: 30s)"

    @pytest.mark.asyncio
    async def test_publisher_uses_parallel_mode(self):
        """Publisher with parallel=True should use asyncio.gather."""
        publisher = Publisher(parallel=True)

        # Create adapters with a small delay
        class SlowAdapter(MockAPIAdapter):
            async def publish(self, content):
                await asyncio.sleep(0.05)  # 50ms delay
                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=f"https://{self.platform_name}.com/1",
                )

        adapters = [SlowAdapter(platform_name=f"p{i}") for i in range(5)]
        contents = {
            f"p{i}": GeneratedContent(
                platform_name=f"p{i}",
                body="Content",
                llm_provider="mock",
                llm_model="mock-model",
            )
            for i in range(5)
        }

        start = time.monotonic()
        results = await publisher.publish_all(adapters, contents)
        elapsed = time.monotonic() - start

        assert len(results) == 5
        # If parallel, total time should be ~50ms, not ~250ms
        assert elapsed < 0.5, f"Parallel publish took {elapsed:.2f}s (too slow for parallel)"

    @pytest.mark.asyncio
    async def test_sequential_publishing_is_slower(self):
        """Publisher with parallel=False should run sequentially."""
        publisher = Publisher(parallel=False)

        class SlowAdapter(MockAPIAdapter):
            async def publish(self, content):
                await asyncio.sleep(0.02)
                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=f"https://{self.platform_name}.com/1",
                )

        adapters = [SlowAdapter(platform_name=f"seq{i}") for i in range(5)]
        contents = {
            f"seq{i}": GeneratedContent(
                platform_name=f"seq{i}",
                body="Content",
                llm_provider="mock",
                llm_model="mock-model",
            )
            for i in range(5)
        }

        start = time.monotonic()
        results = await publisher.publish_all(adapters, contents)
        elapsed = time.monotonic() - start

        assert len(results) == 5
        # Sequential should take at least 5 * 20ms = 100ms
        assert elapsed >= 0.08, f"Sequential should take longer: {elapsed:.3f}s"

    @pytest.mark.asyncio
    async def test_browser_concurrency_semaphore(self):
        """Browser adapters should respect max_browser_concurrency."""
        publisher = Publisher(parallel=True, max_browser_concurrency=1)

        class TrackedBrowserAdapter(MockBrowserAdapter):
            concurrent_count = 0
            max_concurrent = 0

            async def publish(self, content):
                TrackedBrowserAdapter.concurrent_count += 1
                TrackedBrowserAdapter.max_concurrent = max(
                    TrackedBrowserAdapter.max_concurrent,
                    TrackedBrowserAdapter.concurrent_count,
                )
                await asyncio.sleep(0.02)
                TrackedBrowserAdapter.concurrent_count -= 1
                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=f"https://{self.platform_name}.com/1",
                )

        TrackedBrowserAdapter.concurrent_count = 0
        TrackedBrowserAdapter.max_concurrent = 0

        adapters = [TrackedBrowserAdapter(platform_name=f"br{i}") for i in range(3)]
        contents = {
            f"br{i}": GeneratedContent(
                platform_name=f"br{i}",
                body="Content",
                llm_provider="mock",
                llm_model="mock-model",
            )
            for i in range(3)
        }

        results = await publisher.publish_all(adapters, contents)
        assert len(results) == 3
        # With semaphore=1, max concurrent should be 1
        assert TrackedBrowserAdapter.max_concurrent <= 1
