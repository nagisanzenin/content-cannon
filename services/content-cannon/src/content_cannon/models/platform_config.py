"""Platform configuration models."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class PlatformConfig(BaseModel):
    """Configuration for a single platform, loaded from config.yaml."""

    enabled: bool = Field(
        default=False, description="Whether this platform is enabled for publishing"
    )
    settings: dict[str, Any] = Field(
        default_factory=dict,
        description="Platform-specific settings (subreddits, tags, etc.)",
    )
    max_length: Optional[int] = Field(
        default=None, description="Override maximum content length (chars)"
    )
    tone_override: Optional[str] = Field(
        default=None,
        description="Override the culture profile's tone (e.g., 'more casual')",
    )
    canonical_url_enabled: bool = Field(
        default=True,
        description="Whether to include canonical URL in cross-posts",
    )
    delay_seconds: float = Field(
        default=0.0, ge=0.0, description="Delay before publishing (rate limiting)"
    )


class RedditConfig(PlatformConfig):
    """Reddit-specific configuration."""

    class RedditSettings(BaseModel):
        subreddits: list[str] = Field(
            default=["programming"],
            min_length=1,
            description="Subreddits to post to",
        )
        post_type: str = Field(
            default="text",
            pattern="^(text|link)$",
            description="Post type: 'text' for self post, 'link' for link post",
        )
        flair: Optional[str] = Field(
            default=None, description="Post flair if required by subreddit"
        )

    settings: RedditSettings = Field(default_factory=RedditSettings)  # type: ignore[assignment]


class DevtoConfig(PlatformConfig):
    """Dev.to-specific configuration."""

    class DevtoSettings(BaseModel):
        tags: list[str] = Field(
            default=["opensource"],
            max_length=4,
            description="Article tags (max 4)",
        )
        series: Optional[str] = Field(
            default=None, description="Article series name"
        )
        published: bool = Field(
            default=True, description="Publish immediately or save as draft"
        )

    settings: DevtoSettings = Field(default_factory=DevtoSettings)  # type: ignore[assignment]


class TwitterConfig(PlatformConfig):
    """Twitter/X-specific configuration."""

    class TwitterSettings(BaseModel):
        thread: bool = Field(
            default=True,
            description="Auto-thread if content exceeds 280 chars",
        )
        include_hashtags: bool = Field(
            default=False, description="Include hashtags in tweets"
        )
        include_link: bool = Field(
            default=True, description="Include project link in final tweet"
        )

    settings: TwitterSettings = Field(default_factory=TwitterSettings)  # type: ignore[assignment]


class LinkedInConfig(PlatformConfig):
    """LinkedIn-specific configuration."""

    class LinkedInSettings(BaseModel):
        visibility: str = Field(
            default="PUBLIC",
            pattern="^(PUBLIC|CONNECTIONS)$",
            description="Post visibility",
        )

    settings: LinkedInSettings = Field(default_factory=LinkedInSettings)  # type: ignore[assignment]


class HashnodeConfig(PlatformConfig):
    """Hashnode-specific configuration."""

    class HashnodeSettings(BaseModel):
        publication_id: Optional[str] = Field(
            default=None,
            description="Hashnode publication ID (from credentials if not set)",
        )
        enable_table_of_contents: bool = Field(
            default=True, description="Include table of contents"
        )

    settings: HashnodeSettings = Field(default_factory=HashnodeSettings)  # type: ignore[assignment]


class MediumConfig(PlatformConfig):
    """Medium-specific configuration."""

    class MediumSettings(BaseModel):
        publish_status: str = Field(
            default="draft",
            pattern="^(public|draft|unlisted)$",
            description="Publish status",
        )
        tags: list[str] = Field(
            default_factory=list, max_length=5, description="Article tags (max 5)"
        )

    settings: MediumSettings = Field(default_factory=MediumSettings)  # type: ignore[assignment]


class HackerNewsConfig(PlatformConfig):
    """Hacker News-specific configuration."""

    class HNSettings(BaseModel):
        submission_type: str = Field(
            default="show",
            pattern="^(show|link|ask)$",
            description="Submission type: 'show' (Show HN), 'link', or 'ask' (Ask HN)",
        )

    settings: HNSettings = Field(default_factory=HNSettings)  # type: ignore[assignment]


class ProductHuntConfig(PlatformConfig):
    """Product Hunt-specific configuration."""

    class PHSettings(BaseModel):
        tagline_max_length: int = Field(
            default=60, description="Maximum tagline length"
        )

    settings: PHSettings = Field(default_factory=PHSettings)  # type: ignore[assignment]


class LobstersConfig(PlatformConfig):
    """Lobsters-specific configuration."""

    class LobstersSettings(BaseModel):
        tags: list[str] = Field(
            default_factory=list, description="Lobsters tags"
        )

    settings: LobstersSettings = Field(default_factory=LobstersSettings)  # type: ignore[assignment]


class IndieHackersConfig(PlatformConfig):
    """IndieHackers-specific configuration."""

    class IHSettings(BaseModel):
        group: Optional[str] = Field(
            default=None, description="IndieHackers group to post in"
        )

    settings: IHSettings = Field(default_factory=IHSettings)  # type: ignore[assignment]


PLATFORM_CONFIG_MAP: dict[str, type[PlatformConfig]] = {
    "reddit": RedditConfig,
    "devto": DevtoConfig,
    "twitter": TwitterConfig,
    "linkedin": LinkedInConfig,
    "hashnode": HashnodeConfig,
    "medium": MediumConfig,
    "hn": HackerNewsConfig,
    "producthunt": ProductHuntConfig,
    "lobsters": LobstersConfig,
    "indiehackers": IndieHackersConfig,
}
