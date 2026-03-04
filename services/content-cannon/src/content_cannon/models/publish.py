"""Publish result models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class PublishResult(BaseModel):
    """Result of publishing content to a single platform."""

    platform_name: str = Field(description="Platform that was published to")
    success: bool = Field(description="Whether the publish was successful")
    post_url: Optional[HttpUrl] = Field(
        default=None, description="URL of the published post (if successful)"
    )
    error_message: Optional[str] = Field(
        default=None, description="Error description (if failed)"
    )
    error_code: Optional[str] = Field(
        default=None, description="Error code (e.g., '429', 'CAPTCHA', 'AUTH_FAILED')"
    )
    retryable: bool = Field(
        default=False, description="Whether this failure can be retried"
    )

    # Timing
    published_at: Optional[datetime] = Field(
        default=None, description="When the post was published"
    )
    duration_seconds: float = Field(
        default=0.0, description="How long the publish took"
    )

    # Additional metadata
    platform_post_id: Optional[str] = Field(
        default=None, description="Platform-specific post ID"
    )
    metadata: dict[str, str] = Field(
        default_factory=dict,
        description="Additional platform-specific result data",
    )
