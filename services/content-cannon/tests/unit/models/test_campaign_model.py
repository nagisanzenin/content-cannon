"""Tests for Campaign model."""

from datetime import datetime, timezone

from content_cannon.models.campaign import Campaign, CampaignStatus
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


def _make_topic() -> TopicKnowledge:
    return TopicKnowledge(
        raw_input="test",
        input_type=TopicInputType.TEXT,
        name="Test Project",
        one_liner="A test",
        description="Testing",
        key_facts=["Fact 1"],
        value_propositions=["Value 1"],
        target_audience=["Devs"],
        category="opensource",
        llm_provider="mock",
        llm_model="mock-model",
    )


class TestCampaign:
    def test_create_campaign(self) -> None:
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert campaign.status == CampaignStatus.DRAFT
        assert campaign.total_platforms == 2

    def test_update_status_success(self) -> None:
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto"],
            results={
                "reddit": PublishResult(platform_name="reddit", success=True),
                "devto": PublishResult(platform_name="devto", success=True),
            },
            llm_provider="mock",
            llm_model="mock-model",
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.SUCCESS

    def test_update_status_partial(self) -> None:
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto"],
            results={
                "reddit": PublishResult(platform_name="reddit", success=True),
                "devto": PublishResult(platform_name="devto", success=False, error_message="Error"),
            },
            llm_provider="mock",
            llm_model="mock-model",
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.PARTIAL

    def test_update_status_failed(self) -> None:
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit"],
            results={
                "reddit": PublishResult(platform_name="reddit", success=False, error_message="Error"),
            },
            llm_provider="mock",
            llm_model="mock-model",
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.FAILED

    def test_computed_fields(self) -> None:
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto", "twitter"],
            results={
                "reddit": PublishResult(
                    platform_name="reddit",
                    success=True,
                    post_url="https://reddit.com/r/test/123",
                ),
                "devto": PublishResult(platform_name="devto", success=False, error_message="Err"),
            },
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert campaign.success_count == 1
        assert campaign.failure_count == 1
        assert campaign.total_platforms == 3
        assert "devto" in campaign.failed_platforms
        assert "reddit" in campaign.successful_urls

    def test_file_name_generation(self) -> None:
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit"],
            llm_provider="mock",
            llm_model="mock-model",
        )
        filename = campaign.get_file_name()
        assert "abc123" in filename
        assert "test-project" in filename
        assert filename.endswith(".json")

    def test_dry_run_status(self) -> None:
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit"],
            dry_run=True,
            llm_provider="mock",
            llm_model="mock-model",
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.DRAFT
