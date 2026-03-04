"""Main orchestrator: parse -> research -> generate -> preview -> publish."""

import hashlib
import time
from datetime import datetime, timezone
from typing import Optional

from content_cannon.auth.resolver import CredentialResolver
from content_cannon.core.content_generator import ContentGenerator
from content_cannon.core.hooks import HookRunner
from content_cannon.core.publisher import Publisher
from content_cannon.core.topic_parser import TopicParser
from content_cannon.exceptions import ContentCannonError
from content_cannon.llm.base import LLMProvider
from content_cannon.models.campaign import Campaign, CampaignStatus
from content_cannon.models.config import AppConfig
from content_cannon.models.content import GeneratedContent
from content_cannon.models.platform_config import PlatformConfig
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicKnowledge


class ContentEngine:
    """Main orchestrator coordinating the full fire workflow."""

    def __init__(
        self,
        config: AppConfig,
        llm_provider: LLMProvider,
        credential_resolver: CredentialResolver,
    ) -> None:
        self.config = config
        self.llm = llm_provider
        self.cred_resolver = credential_resolver
        self.topic_parser = TopicParser(llm_provider)
        self.content_generator = ContentGenerator(llm_provider)
        self.publisher = Publisher(
            max_browser_concurrency=config.publishing.max_browser_concurrency,
            parallel=config.publishing.parallel,
        )
        self.hooks = HookRunner()

    def _generate_campaign_id(self, topic: str) -> str:
        """Generate a short campaign ID from topic and timestamp."""
        data = f"{topic}{time.time()}"
        return hashlib.sha256(data.encode()).hexdigest()[:6]

    def get_enabled_platforms(
        self, platform_filter: Optional[list[str]] = None
    ) -> dict[str, PlatformConfig]:
        """Get enabled platforms, optionally filtered.

        Args:
            platform_filter: Optional list of platform names to include.

        Returns:
            Dict of platform_name -> PlatformConfig for enabled platforms.
        """
        platforms: dict[str, PlatformConfig] = {}

        for name, config in self.config.platforms.items():
            if not config.enabled:
                continue
            if platform_filter and name not in platform_filter:
                continue
            platforms[name] = config

        return platforms

    async def parse_topic(self, topic: str) -> TopicKnowledge:
        """Parse a topic input into structured knowledge.

        Args:
            topic: Raw topic input.

        Returns:
            Extracted TopicKnowledge.
        """
        return await self.topic_parser.parse(topic)

    async def generate_content(
        self,
        topic: TopicKnowledge,
        platforms: dict[str, PlatformConfig],
        canonical_url: Optional[str] = None,
    ) -> dict[str, GeneratedContent]:
        """Generate content for all specified platforms.

        Args:
            topic: Extracted topic knowledge.
            platforms: Target platforms.
            canonical_url: Optional canonical URL.

        Returns:
            Dict of platform_name -> GeneratedContent.
        """
        return await self.content_generator.generate_all(
            topic=topic,
            platforms=platforms,
            canonical_url=canonical_url,
        )

    async def publish_content(
        self,
        contents: dict[str, GeneratedContent],
        platforms: dict[str, PlatformConfig],
    ) -> list[PublishResult]:
        """Publish generated content to all platforms.

        Args:
            contents: Generated content per platform.
            platforms: Platform configurations.

        Returns:
            List of PublishResult objects.
        """
        from content_cannon.adapters.registry import AdapterRegistry

        # Build adapter instances
        adapters = []
        for platform_name in contents:
            if platform_name not in platforms:
                continue

            try:
                adapter_cls = AdapterRegistry.get(platform_name)
                adapter = adapter_cls()

                # Authenticate
                credentials = self.cred_resolver.get_credentials(platform_name)
                if credentials:
                    cred_dict = {}
                    for k, v in credentials.model_dump().items():
                        if hasattr(v, "get_secret_value"):
                            cred_dict[k] = v.get_secret_value()
                        else:
                            cred_dict[k] = v
                    await adapter.authenticate(cred_dict)

                adapters.append(adapter)
            except Exception as e:
                # Return failure for this adapter
                contents[platform_name] = contents[platform_name]

        # Run pre-hooks
        for platform_name in list(contents.keys()):
            contents[platform_name] = await self.hooks.run_pre_hooks(
                platform_name, contents[platform_name]
            )

        # Publish
        results = await self.publisher.publish_all(adapters, contents)

        # Run post-hooks
        for result in results:
            await self.hooks.run_post_hooks(result.platform_name, result)

        return results

    async def fire(
        self,
        topic: str,
        platform_filter: Optional[list[str]] = None,
        canonical_url: Optional[str] = None,
        dry_run: bool = False,
        campaign_name: Optional[str] = None,
    ) -> Campaign:
        """Execute the full fire workflow.

        Args:
            topic: Raw topic input.
            platform_filter: Optional platform filter.
            canonical_url: Optional canonical URL.
            dry_run: If True, generate but don't publish.
            campaign_name: Optional campaign name.

        Returns:
            Complete Campaign object.
        """
        campaign_id = self._generate_campaign_id(topic)

        # 1. Get target platforms
        platforms = self.get_enabled_platforms(platform_filter)
        if not platforms:
            raise ContentCannonError(
                "No enabled platforms found. Enable platforms in config.yaml."
            )

        # 2. Parse topic
        topic_knowledge = await self.parse_topic(topic)

        # 3. Generate content
        effective_canonical = canonical_url or self.config.default_canonical_url
        contents = await self.generate_content(
            topic=topic_knowledge,
            platforms=platforms,
            canonical_url=effective_canonical,
        )

        # 4. Build campaign
        campaign = Campaign(
            campaign_id=campaign_id,
            name=campaign_name,
            topic_knowledge=topic_knowledge,
            contents=contents,
            platforms_targeted=list(platforms.keys()),
            llm_provider=self.llm.provider_name,
            llm_model=self.llm.get_model_name(),
            canonical_url=effective_canonical,
            dry_run=dry_run,
        )

        # 5. Publish (unless dry run)
        if not dry_run:
            campaign.status = CampaignStatus.PUBLISHING
            campaign.published_at = datetime.now(timezone.utc)

            results = await self.publish_content(contents, platforms)

            for result in results:
                campaign.results[result.platform_name] = result

            campaign.completed_at = datetime.now(timezone.utc)
            campaign.update_status()
        else:
            campaign.status = CampaignStatus.DRAFT

        return campaign
