"""Campaign CRUD: create, load, update, list, delete."""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from content_cannon.config.paths import get_campaigns_dir
from content_cannon.exceptions import CampaignError
from content_cannon.models.campaign import Campaign, CampaignStatus


class CampaignManager:
    """Manages campaign persistence: save, load, list, retry."""

    def __init__(self, campaigns_dir: Optional[Path] = None) -> None:
        self.campaigns_dir = campaigns_dir or get_campaigns_dir()
        self.campaigns_dir.mkdir(parents=True, exist_ok=True)

    def save(self, campaign: Campaign) -> Path:
        """Save a campaign to disk as JSON.

        Args:
            campaign: The campaign to save.

        Returns:
            Path to the saved campaign file.
        """
        file_name = campaign.get_file_name()
        file_path = self.campaigns_dir / file_name

        data = campaign.model_dump_json(indent=2)
        file_path.write_text(data, encoding="utf-8")

        return file_path

    def load(self, campaign_id: str) -> Campaign:
        """Load a campaign by its ID.

        Args:
            campaign_id: The campaign identifier (short hash).

        Returns:
            The loaded Campaign.

        Raises:
            CampaignError: If campaign not found.
        """
        # Search for the campaign file
        for file_path in self.campaigns_dir.glob("*.json"):
            if campaign_id in file_path.name:
                try:
                    data = file_path.read_text(encoding="utf-8")
                    return Campaign.model_validate_json(data)
                except Exception as e:
                    raise CampaignError(
                        f"Failed to load campaign {campaign_id}: {e}"
                    )

        raise CampaignError(
            f"Campaign '{campaign_id}' not found in {self.campaigns_dir}"
        )

    def list_campaigns(
        self,
        limit: int = 20,
        status_filter: Optional[str] = None,
    ) -> list[Campaign]:
        """List campaigns, most recent first.

        Args:
            limit: Maximum number of campaigns to return.
            status_filter: Optional status filter (all, success, partial, failed, draft).

        Returns:
            List of Campaign objects.
        """
        campaigns: list[Campaign] = []

        json_files = sorted(
            self.campaigns_dir.glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        for file_path in json_files[:limit * 2]:  # Load extra in case of filter
            try:
                data = file_path.read_text(encoding="utf-8")
                campaign = Campaign.model_validate_json(data)

                if status_filter and status_filter != "all":
                    if campaign.status.value != status_filter:
                        continue

                campaigns.append(campaign)

                if len(campaigns) >= limit:
                    break
            except Exception:
                # Skip corrupted campaign files
                continue

        return campaigns

    def update(self, campaign: Campaign) -> Path:
        """Update an existing campaign (overwrites the file).

        Args:
            campaign: The updated campaign.

        Returns:
            Path to the saved file.
        """
        # Delete old file if it exists with a different name
        for file_path in self.campaigns_dir.glob(f"*{campaign.campaign_id}*.json"):
            file_path.unlink()

        return self.save(campaign)

    def delete(self, campaign_id: str) -> bool:
        """Delete a campaign by ID.

        Args:
            campaign_id: The campaign identifier.

        Returns:
            True if a campaign was deleted.
        """
        for file_path in self.campaigns_dir.glob("*.json"):
            if campaign_id in file_path.name:
                file_path.unlink()
                return True
        return False

    def get_failed_platforms(self, campaign_id: str) -> list[str]:
        """Get the list of failed platforms for a campaign.

        Args:
            campaign_id: The campaign identifier.

        Returns:
            List of failed platform names.
        """
        campaign = self.load(campaign_id)
        return campaign.failed_platforms
