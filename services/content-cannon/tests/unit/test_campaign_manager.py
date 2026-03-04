"""Tests for campaign manager."""

import pytest
from pathlib import Path

from content_cannon.campaigns.manager import CampaignManager
from content_cannon.exceptions import CampaignError
from content_cannon.models.campaign import Campaign, CampaignStatus
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


def _make_campaign(campaign_id: str = "abc123", status: CampaignStatus = CampaignStatus.SUCCESS) -> Campaign:
    topic = TopicKnowledge(
        raw_input="test",
        input_type=TopicInputType.TEXT,
        name="Test",
        one_liner="Test",
        description="Test",
        key_facts=["Fact"],
        value_propositions=["Value"],
        target_audience=["Devs"],
        category="opensource",
        llm_provider="mock",
        llm_model="mock-model",
    )
    return Campaign(
        campaign_id=campaign_id,
        topic_knowledge=topic,
        platforms_targeted=["reddit"],
        llm_provider="mock",
        llm_model="mock-model",
        status=status,
    )


class TestCampaignManager:
    def test_save_and_load(self, temp_dir: Path) -> None:
        manager = CampaignManager(temp_dir)
        campaign = _make_campaign()

        manager.save(campaign)
        loaded = manager.load("abc123")

        assert loaded.campaign_id == "abc123"
        assert loaded.topic_knowledge.name == "Test"

    def test_list_campaigns(self, temp_dir: Path) -> None:
        manager = CampaignManager(temp_dir)

        manager.save(_make_campaign("id1"))
        manager.save(_make_campaign("id2"))
        manager.save(_make_campaign("id3"))

        campaigns = manager.list_campaigns()
        assert len(campaigns) == 3

    def test_list_with_limit(self, temp_dir: Path) -> None:
        manager = CampaignManager(temp_dir)

        for i in range(5):
            manager.save(_make_campaign(f"id{i}"))

        campaigns = manager.list_campaigns(limit=2)
        assert len(campaigns) == 2

    def test_list_with_status_filter(self, temp_dir: Path) -> None:
        manager = CampaignManager(temp_dir)

        manager.save(_make_campaign("s1", CampaignStatus.SUCCESS))
        manager.save(_make_campaign("f1", CampaignStatus.FAILED))
        manager.save(_make_campaign("d1", CampaignStatus.DRAFT))

        success_only = manager.list_campaigns(status_filter="success")
        assert all(c.status == CampaignStatus.SUCCESS for c in success_only)

    def test_delete_campaign(self, temp_dir: Path) -> None:
        manager = CampaignManager(temp_dir)
        manager.save(_make_campaign("del1"))

        result = manager.delete("del1")
        assert result is True

        with pytest.raises(CampaignError):
            manager.load("del1")

    def test_load_nonexistent(self, temp_dir: Path) -> None:
        manager = CampaignManager(temp_dir)

        with pytest.raises(CampaignError):
            manager.load("nonexistent")

    def test_update_campaign(self, temp_dir: Path) -> None:
        manager = CampaignManager(temp_dir)
        campaign = _make_campaign("upd1")
        manager.save(campaign)

        campaign.status = CampaignStatus.PARTIAL
        campaign.results["reddit"] = PublishResult(
            platform_name="reddit",
            success=False,
            error_message="Rate limit",
        )
        manager.update(campaign)

        loaded = manager.load("upd1")
        assert loaded.status == CampaignStatus.PARTIAL
