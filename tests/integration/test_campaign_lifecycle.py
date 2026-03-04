"""Integration tests for the full campaign lifecycle.

Validates:
- Campaign creation with topic, content, and results
- Campaign save to disk and reload from JSON
- Campaign status transitions (DRAFT -> PUBLISHING -> SUCCESS/PARTIAL/FAILED)
- Retry of failed platforms without regenerating successful content
- Campaign listing, filtering, deletion
- Campaign computed fields (success_count, failure_count, failed_platforms)
- Dry-run campaigns saved as DRAFT
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from content_cannon.campaigns.manager import CampaignManager
from content_cannon.exceptions import CampaignError
from content_cannon.models.campaign import Campaign, CampaignStatus
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


def _make_topic(name: str = "Test Project") -> TopicKnowledge:
    """Create a TopicKnowledge fixture."""
    return TopicKnowledge(
        raw_input=f"Project {name}",
        input_type=TopicInputType.TEXT,
        name=name,
        one_liner=f"{name} is great",
        description=f"Description of {name}.",
        key_facts=["Written in Python", "Open source"],
        value_propositions=["Saves time"],
        target_audience=["Developers"],
        category="opensource",
        llm_provider="mock",
        llm_model="mock-model",
    )


def _make_content(platform: str) -> GeneratedContent:
    """Create a GeneratedContent fixture."""
    return GeneratedContent(
        platform_name=platform,
        title=f"Post for {platform}",
        body=f"This is content for {platform}.",
        tags=["test", "python"],
        llm_provider="mock",
        llm_model="mock-model",
    )


def _make_result(platform: str, success: bool = True, error: str | None = None) -> PublishResult:
    """Create a PublishResult fixture."""
    return PublishResult(
        platform_name=platform,
        success=success,
        post_url=f"https://{platform}.com/post/123" if success else None,
        error_message=error,
        retryable=not success,
        published_at=datetime.now(timezone.utc) if success else None,
        duration_seconds=1.5,
    )


class TestCampaignCreation:
    """Tests for creating campaigns."""

    def test_create_draft_campaign(self):
        """A new campaign should start as DRAFT."""
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto", "twitter"],
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert campaign.status == CampaignStatus.DRAFT
        assert campaign.total_platforms == 3
        assert campaign.success_count == 0
        assert campaign.failure_count == 0

    def test_campaign_with_contents(self):
        """Campaign should store generated content per platform."""
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            contents={
                "reddit": _make_content("reddit"),
                "devto": _make_content("devto"),
            },
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert len(campaign.contents) == 2
        assert campaign.contents["reddit"].platform_name == "reddit"
        assert campaign.contents["devto"].platform_name == "devto"

    def test_dry_run_campaign(self):
        """Dry-run campaign should stay DRAFT after update_status."""
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit"],
            llm_provider="mock",
            llm_model="mock-model",
            dry_run=True,
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.DRAFT


class TestCampaignStatusTransitions:
    """Tests for campaign status based on publish results."""

    def test_all_success(self):
        """All platforms succeed -> SUCCESS."""
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto"],
            results={
                "reddit": _make_result("reddit", success=True),
                "devto": _make_result("devto", success=True),
            },
            llm_provider="mock",
            llm_model="mock-model",
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.SUCCESS
        assert campaign.success_count == 2
        assert campaign.failure_count == 0

    def test_all_failed(self):
        """All platforms fail -> FAILED."""
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto"],
            results={
                "reddit": _make_result("reddit", success=False, error="Rate limited"),
                "devto": _make_result("devto", success=False, error="Auth failed"),
            },
            llm_provider="mock",
            llm_model="mock-model",
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.FAILED
        assert campaign.success_count == 0
        assert campaign.failure_count == 2

    def test_partial_failure(self):
        """Some succeed, some fail -> PARTIAL."""
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto", "twitter"],
            results={
                "reddit": _make_result("reddit", success=True),
                "devto": _make_result("devto", success=False, error="Error"),
                "twitter": _make_result("twitter", success=True),
            },
            llm_provider="mock",
            llm_model="mock-model",
        )
        campaign.update_status()
        assert campaign.status == CampaignStatus.PARTIAL
        assert campaign.success_count == 2
        assert campaign.failure_count == 1
        assert "devto" in campaign.failed_platforms
        assert "reddit" in campaign.successful_urls


class TestCampaignPersistence:
    """Tests for saving and loading campaigns."""

    def test_save_and_reload(self, temp_dir: Path):
        """Campaign should survive a save/load round-trip."""
        manager = CampaignManager(temp_dir)

        campaign = Campaign(
            campaign_id="save01",
            name="My Campaign",
            topic_knowledge=_make_topic("Save Test"),
            contents={
                "reddit": _make_content("reddit"),
                "devto": _make_content("devto"),
            },
            results={
                "reddit": _make_result("reddit", success=True),
                "devto": _make_result("devto", success=False, error="Timeout"),
            },
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.PARTIAL,
        )

        manager.save(campaign)
        loaded = manager.load("save01")

        assert loaded.campaign_id == "save01"
        assert loaded.name == "My Campaign"
        assert loaded.topic_knowledge.name == "Save Test"
        assert len(loaded.contents) == 2
        assert len(loaded.results) == 2
        assert loaded.results["reddit"].success is True
        assert loaded.results["devto"].success is False
        assert loaded.status == CampaignStatus.PARTIAL

    def test_campaign_file_is_valid_json(self, temp_dir: Path):
        """Saved campaign file should be valid JSON."""
        manager = CampaignManager(temp_dir)

        campaign = Campaign(
            campaign_id="json01",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit"],
            llm_provider="mock",
            llm_model="mock-model",
        )
        saved_path = manager.save(campaign)

        # Read the file and parse as JSON
        raw = saved_path.read_text(encoding="utf-8")
        data = json.loads(raw)
        assert data["campaign_id"] == "json01"
        assert "topic_knowledge" in data

    def test_file_name_format(self, temp_dir: Path):
        """Campaign file name should contain date, topic name, and campaign ID."""
        manager = CampaignManager(temp_dir)

        campaign = Campaign(
            campaign_id="fn0001",
            topic_knowledge=_make_topic("File Name Test"),
            platforms_targeted=["reddit"],
            llm_provider="mock",
            llm_model="mock-model",
        )
        filename = campaign.get_file_name()
        assert "fn0001" in filename
        assert "file-name-test" in filename
        assert filename.endswith(".json")


class TestCampaignRetryFlow:
    """Tests for the retry-failed-platforms workflow."""

    def test_identify_failed_platforms(self, temp_dir: Path):
        """CampaignManager should identify which platforms failed."""
        manager = CampaignManager(temp_dir)

        campaign = Campaign(
            campaign_id="retry1",
            topic_knowledge=_make_topic(),
            contents={
                "reddit": _make_content("reddit"),
                "devto": _make_content("devto"),
                "twitter": _make_content("twitter"),
            },
            results={
                "reddit": _make_result("reddit", success=True),
                "devto": _make_result("devto", success=False, error="Rate limited"),
                "twitter": _make_result("twitter", success=False, error="Auth expired"),
            },
            platforms_targeted=["reddit", "devto", "twitter"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.PARTIAL,
        )
        manager.save(campaign)

        failed = manager.get_failed_platforms("retry1")
        assert set(failed) == {"devto", "twitter"}

    def test_update_campaign_after_retry(self, temp_dir: Path):
        """After retry, updated campaign should reflect new results."""
        manager = CampaignManager(temp_dir)

        # Initial campaign with failures
        campaign = Campaign(
            campaign_id="retry2",
            topic_knowledge=_make_topic(),
            contents={
                "reddit": _make_content("reddit"),
                "devto": _make_content("devto"),
            },
            results={
                "reddit": _make_result("reddit", success=True),
                "devto": _make_result("devto", success=False, error="Timeout"),
            },
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.PARTIAL,
        )
        manager.save(campaign)

        # Simulate retry: devto now succeeds
        loaded = manager.load("retry2")
        loaded.results["devto"] = _make_result("devto", success=True)
        loaded.update_status()

        assert loaded.status == CampaignStatus.SUCCESS
        assert loaded.success_count == 2
        assert loaded.failure_count == 0

        manager.update(loaded)
        reloaded = manager.load("retry2")
        assert reloaded.status == CampaignStatus.SUCCESS

    def test_retry_preserves_successful_content(self, temp_dir: Path):
        """Retry should not require regenerating content for successful platforms."""
        manager = CampaignManager(temp_dir)

        original_content = _make_content("reddit")
        original_content_body = original_content.body

        campaign = Campaign(
            campaign_id="retry3",
            topic_knowledge=_make_topic(),
            contents={
                "reddit": original_content,
                "devto": _make_content("devto"),
            },
            results={
                "reddit": _make_result("reddit", success=True),
                "devto": _make_result("devto", success=False, error="Error"),
            },
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.PARTIAL,
        )
        manager.save(campaign)

        # Load and check that content is preserved
        loaded = manager.load("retry3")
        assert loaded.contents["reddit"].body == original_content_body
        # Only devto needs retry - reddit content is untouched
        assert loaded.contents["devto"].body == "This is content for devto."


class TestCampaignListing:
    """Tests for listing and filtering campaigns."""

    def test_list_all_campaigns(self, temp_dir: Path):
        """List should return all campaigns."""
        manager = CampaignManager(temp_dir)

        for i in range(3):
            campaign = Campaign(
                campaign_id=f"list{i}",
                topic_knowledge=_make_topic(f"Project {i}"),
                platforms_targeted=["reddit"],
                llm_provider="mock",
                llm_model="mock-model",
            )
            manager.save(campaign)

        campaigns = manager.list_campaigns()
        assert len(campaigns) == 3

    def test_list_with_limit(self, temp_dir: Path):
        """Limit parameter should cap the number of results."""
        manager = CampaignManager(temp_dir)

        for i in range(5):
            campaign = Campaign(
                campaign_id=f"lim{i}",
                topic_knowledge=_make_topic(f"Project {i}"),
                platforms_targeted=["reddit"],
                llm_provider="mock",
                llm_model="mock-model",
            )
            manager.save(campaign)

        campaigns = manager.list_campaigns(limit=2)
        assert len(campaigns) == 2

    def test_list_with_status_filter(self, temp_dir: Path):
        """Status filter should return only matching campaigns."""
        manager = CampaignManager(temp_dir)

        for status in [CampaignStatus.SUCCESS, CampaignStatus.FAILED, CampaignStatus.DRAFT]:
            campaign = Campaign(
                campaign_id=f"flt{status.value}",
                topic_knowledge=_make_topic(),
                platforms_targeted=["reddit"],
                llm_provider="mock",
                llm_model="mock-model",
                status=status,
            )
            manager.save(campaign)

        success_only = manager.list_campaigns(status_filter="success")
        assert all(c.status == CampaignStatus.SUCCESS for c in success_only)
        assert len(success_only) >= 1

    def test_delete_campaign(self, temp_dir: Path):
        """Deleted campaign should not be loadable."""
        manager = CampaignManager(temp_dir)

        campaign = Campaign(
            campaign_id="del01",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit"],
            llm_provider="mock",
            llm_model="mock-model",
        )
        manager.save(campaign)

        result = manager.delete("del01")
        assert result is True

        with pytest.raises(CampaignError):
            manager.load("del01")

    def test_load_nonexistent_campaign(self, temp_dir: Path):
        """Loading a nonexistent campaign should raise CampaignError."""
        manager = CampaignManager(temp_dir)

        with pytest.raises(CampaignError, match="not found"):
            manager.load("nonexistent_id")
