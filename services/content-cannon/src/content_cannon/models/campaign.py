"""Campaign models."""

from datetime import datetime, timezone
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, Field, computed_field
from slugify import slugify

from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicKnowledge


class CampaignStatus(StrEnum):
    """Campaign lifecycle status."""

    DRAFT = "draft"
    PUBLISHING = "publishing"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class Campaign(BaseModel):
    """A complete content distribution campaign."""

    # Identity
    campaign_id: str = Field(description="Unique campaign identifier (short hash)")
    name: Optional[str] = Field(
        default=None, description="User-provided campaign name"
    )

    # Topic
    topic_knowledge: TopicKnowledge = Field(description="Parsed topic knowledge")

    # Generated content per platform
    contents: dict[str, GeneratedContent] = Field(
        default_factory=dict,
        description="Generated content keyed by platform_name",
    )

    # Publish results per platform
    results: dict[str, PublishResult] = Field(
        default_factory=dict,
        description="Publish results keyed by platform_name",
    )

    # Configuration snapshot
    platforms_targeted: list[str] = Field(
        description="List of platform names targeted"
    )
    llm_provider: str = Field(
        description="LLM provider used for this campaign"
    )
    llm_model: str = Field(description="LLM model used for this campaign")
    canonical_url: Optional[str] = Field(
        default=None, description="Canonical URL set for this campaign"
    )

    # Timestamps
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When the campaign was created",
    )
    published_at: Optional[datetime] = Field(
        default=None, description="When publishing started"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="When publishing completed (or failed)"
    )

    # Status
    status: CampaignStatus = Field(
        default=CampaignStatus.DRAFT, description="Current campaign status"
    )
    dry_run: bool = Field(default=False, description="Whether this was a dry run")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def success_count(self) -> int:
        """Number of platforms that published successfully."""
        return sum(1 for r in self.results.values() if r.success)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def failure_count(self) -> int:
        """Number of platforms that failed."""
        return sum(1 for r in self.results.values() if not r.success)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_platforms(self) -> int:
        """Total number of targeted platforms."""
        return len(self.platforms_targeted)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def failed_platforms(self) -> list[str]:
        """List of platform names that failed."""
        return [
            name for name, result in self.results.items() if not result.success
        ]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def successful_urls(self) -> dict[str, str]:
        """Map of platform name to published URL for successful publishes."""
        return {
            name: str(result.post_url)
            for name, result in self.results.items()
            if result.success and result.post_url
        }

    def get_file_name(self) -> str:
        """Generate a filesystem-safe file name for this campaign.

        Uses python-slugify to properly sanitize the topic name, handling
        unicode, special characters, path separators, and other unsafe chars.
        """
        date_str = self.created_at.strftime("%Y-%m-%d")
        safe_name = slugify(self.topic_knowledge.name, max_length=30)
        if not safe_name:
            safe_name = "untitled"
        return f"{date_str}_{safe_name}_{self.campaign_id}.json"

    def update_status(self) -> None:
        """Update status based on current results."""
        if self.dry_run:
            self.status = CampaignStatus.DRAFT
        elif not self.results:
            self.status = CampaignStatus.DRAFT
        elif all(r.success for r in self.results.values()):
            self.status = CampaignStatus.SUCCESS
        elif any(r.success for r in self.results.values()):
            self.status = CampaignStatus.PARTIAL
        else:
            self.status = CampaignStatus.FAILED
