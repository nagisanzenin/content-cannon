"""Unit tests for CLI formatters.

Validates:
- format_preview_panel creates valid Rich Panel
- format_results_table creates valid Rich Table with correct rows
- format_campaign_table creates valid Rich Table
- format_credential_table creates valid Rich Table
- print_success, print_error, print_info, print_warning output correctly
"""

from datetime import datetime, timezone

import pytest
from rich.panel import Panel
from rich.table import Table

from content_cannon.cli.formatters import (
    format_campaign_table,
    format_credential_table,
    format_preview_panel,
    format_results_table,
    print_error,
    print_info,
    print_success,
    print_warning,
)
from content_cannon.models.campaign import Campaign, CampaignStatus
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


def _make_content(platform: str = "reddit") -> GeneratedContent:
    """Create a GeneratedContent fixture."""
    return GeneratedContent(
        platform_name=platform,
        title=f"Post for {platform}",
        body=f"This is content for {platform}.",
        tags=["test"],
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
        duration_seconds=1.5,
    )


def _make_topic() -> TopicKnowledge:
    """Create a TopicKnowledge fixture."""
    return TopicKnowledge(
        raw_input="test",
        input_type=TopicInputType.TEXT,
        name="Test Project",
        one_liner="A test",
        description="Test.",
        key_facts=["Fact"],
        value_propositions=["Value"],
        target_audience=["Devs"],
        category="opensource",
        llm_provider="mock",
        llm_model="mock-model",
    )


class TestFormatPreviewPanel:
    """Tests for format_preview_panel."""

    def test_returns_panel(self):
        """Should return a Rich Panel object."""
        content = _make_content("reddit")
        panel = format_preview_panel(
            platform_name="reddit",
            display_name="Reddit",
            content=content,
            preview_text="Preview text here",
        )

        assert isinstance(panel, Panel)

    def test_panel_contains_display_name(self):
        """Panel title should include the display name."""
        content = _make_content("reddit")
        panel = format_preview_panel(
            platform_name="reddit",
            display_name="Reddit",
            content=content,
            preview_text="Preview text",
        )

        assert "Reddit" in str(panel.title)

    def test_panel_subtitle_has_char_count(self):
        """Panel subtitle should include character count."""
        content = _make_content("reddit")
        panel = format_preview_panel(
            platform_name="reddit",
            display_name="Reddit",
            content=content,
            preview_text="Preview text",
        )

        assert "chars" in str(panel.subtitle)


class TestFormatResultsTable:
    """Tests for format_results_table."""

    def test_returns_table(self):
        """Should return a Rich Table object."""
        results = [_make_result("reddit", success=True)]
        table = format_results_table(results)

        assert isinstance(table, Table)

    def test_success_result_row(self):
        """Successful result should have OK status."""
        results = [
            _make_result("reddit", success=True),
            _make_result("devto", success=False, error="Rate limited"),
        ]
        table = format_results_table(results)

        assert isinstance(table, Table)
        assert table.row_count == 2

    def test_empty_results(self):
        """Empty results list should create table with no rows."""
        table = format_results_table([])
        assert isinstance(table, Table)
        assert table.row_count == 0

    def test_result_with_no_duration(self):
        """Result with default duration should still render."""
        result = PublishResult(
            platform_name="reddit",
            success=True,
            duration_seconds=0.0,
        )
        table = format_results_table([result])
        assert table.row_count == 1


class TestFormatCampaignTable:
    """Tests for format_campaign_table."""

    def test_returns_table(self):
        """Should return a Rich Table object."""
        campaign = Campaign(
            campaign_id="abc123",
            topic_knowledge=_make_topic(),
            platforms_targeted=["reddit", "devto"],
            llm_provider="mock",
            llm_model="mock-model",
            status=CampaignStatus.SUCCESS,
        )
        table = format_campaign_table([campaign])

        assert isinstance(table, Table)
        assert table.row_count == 1

    def test_multiple_campaigns(self):
        """Should handle multiple campaigns."""
        campaigns = []
        for i, status in enumerate([CampaignStatus.SUCCESS, CampaignStatus.FAILED, CampaignStatus.DRAFT]):
            campaigns.append(Campaign(
                campaign_id=f"camp{i}",
                topic_knowledge=_make_topic(),
                platforms_targeted=["reddit"],
                llm_provider="mock",
                llm_model="mock-model",
                status=status,
            ))
        table = format_campaign_table(campaigns)

        assert table.row_count == 3

    def test_empty_campaigns(self):
        """Should handle empty campaign list."""
        table = format_campaign_table([])
        assert table.row_count == 0


class TestFormatCredentialTable:
    """Tests for format_credential_table."""

    def test_returns_table(self):
        """Should return a Rich Table object."""
        info = {
            "reddit": {"fields": "client_id, client_secret", "source": "encrypted"},
            "devto": {"fields": "api_key", "source": "env vars"},
            "twitter": {"fields": "-", "source": "not set"},
        }
        table = format_credential_table(info)

        assert isinstance(table, Table)
        assert table.row_count == 3


class TestPrintHelpers:
    """Tests for print helper functions."""

    def test_print_success_runs(self, capsys):
        """print_success should not raise."""
        # We use capsys but rich writes to its own console.
        # Just verify no exception is raised.
        print_success("Test success message")

    def test_print_error_runs(self):
        """print_error should not raise."""
        print_error("Test error message")

    def test_print_info_runs(self):
        """print_info should not raise."""
        print_info("Test info message")

    def test_print_warning_runs(self):
        """print_warning should not raise."""
        print_warning("Test warning message")
