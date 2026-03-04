# Data Models — Content Cannon

All models use **Pydantic v2** with strict validation, JSON serialization, and full type annotations.

---

## 1. TopicKnowledge

Represents parsed knowledge about a topic, extracted from input (URL, file, or text) via LLM.

**Maps to**: FR-001, FR-002

```python
from datetime import datetime
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class TopicInputType(StrEnum):
    """How the topic was provided."""
    URL = "url"
    FILE = "file"
    TEXT = "text"


class TopicKnowledge(BaseModel):
    """Structured knowledge about a topic, extracted by LLM from raw input."""

    # Input metadata
    raw_input: str = Field(
        description="Original topic input as provided by user"
    )
    input_type: TopicInputType = Field(
        description="How the topic was provided (url, file, text)"
    )
    source_url: Optional[HttpUrl] = Field(
        default=None,
        description="Source URL if input was a URL"
    )

    # Extracted knowledge
    name: str = Field(
        description="Short name/title for the topic (e.g., project name)"
    )
    one_liner: str = Field(
        max_length=280,
        description="One-sentence description suitable for a tweet"
    )
    description: str = Field(
        description="2-3 paragraph detailed description"
    )
    key_facts: list[str] = Field(
        min_length=1,
        description="Key facts about the topic (3-10 items)"
    )
    features: list[str] = Field(
        default_factory=list,
        description="Notable features or capabilities"
    )
    value_propositions: list[str] = Field(
        min_length=1,
        description="Why someone should care about this (2-5 items)"
    )
    target_audience: list[str] = Field(
        description="Who this is for (e.g., 'Python developers', 'DevOps engineers')"
    )
    tech_stack: list[str] = Field(
        default_factory=list,
        description="Technologies used (e.g., 'Rust', 'PostgreSQL', 'React')"
    )
    related_urls: list[HttpUrl] = Field(
        default_factory=list,
        description="URLs related to the topic (docs, demo, repo)"
    )
    category: str = Field(
        description="Category: opensource, product, blogpost, tutorial, announcement"
    )

    # Metadata
    extracted_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this knowledge was extracted"
    )
    llm_provider: str = Field(
        description="Which LLM provider was used for extraction"
    )
    llm_model: str = Field(
        description="Which model was used for extraction"
    )
```

---

## 2. PlatformConfig

Per-platform configuration from the user's `config.yaml`.

**Maps to**: FR-013, US-009

```python
from typing import Any, Optional

from pydantic import BaseModel, Field


class PlatformConfig(BaseModel):
    """Configuration for a single platform, loaded from config.yaml."""

    enabled: bool = Field(
        default=False,
        description="Whether this platform is enabled for publishing"
    )
    # Platform-specific settings (varies by adapter)
    settings: dict[str, Any] = Field(
        default_factory=dict,
        description="Platform-specific settings (subreddits, tags, etc.)"
    )
    # Content generation overrides
    max_length: Optional[int] = Field(
        default=None,
        description="Override maximum content length (chars)"
    )
    tone_override: Optional[str] = Field(
        default=None,
        description="Override the culture profile's tone (e.g., 'more casual')"
    )
    canonical_url_enabled: bool = Field(
        default=True,
        description="Whether to include canonical URL in cross-posts"
    )
    # Publishing behavior
    delay_seconds: float = Field(
        default=0.0,
        ge=0.0,
        description="Delay before publishing (rate limiting)"
    )


class RedditConfig(PlatformConfig):
    """Reddit-specific configuration."""

    class RedditSettings(BaseModel):
        subreddits: list[str] = Field(
            default=["programming"],
            min_length=1,
            description="Subreddits to post to"
        )
        post_type: str = Field(
            default="text",
            pattern="^(text|link)$",
            description="Post type: 'text' for self post, 'link' for link post"
        )
        flair: Optional[str] = Field(
            default=None,
            description="Post flair if required by subreddit"
        )

    settings: RedditSettings = Field(default_factory=RedditSettings)


class DevtoConfig(PlatformConfig):
    """Dev.to-specific configuration."""

    class DevtoSettings(BaseModel):
        tags: list[str] = Field(
            default=["opensource"],
            max_length=4,
            description="Article tags (max 4)"
        )
        series: Optional[str] = Field(
            default=None,
            description="Article series name"
        )
        published: bool = Field(
            default=True,
            description="Publish immediately or save as draft"
        )

    settings: DevtoSettings = Field(default_factory=DevtoSettings)


class TwitterConfig(PlatformConfig):
    """Twitter/X-specific configuration."""

    class TwitterSettings(BaseModel):
        thread: bool = Field(
            default=True,
            description="Auto-thread if content exceeds 280 chars"
        )
        include_hashtags: bool = Field(
            default=False,
            description="Include hashtags in tweets"
        )
        include_link: bool = Field(
            default=True,
            description="Include project link in final tweet"
        )

    settings: TwitterSettings = Field(default_factory=TwitterSettings)


class LinkedInConfig(PlatformConfig):
    """LinkedIn-specific configuration."""

    class LinkedInSettings(BaseModel):
        visibility: str = Field(
            default="PUBLIC",
            pattern="^(PUBLIC|CONNECTIONS)$",
            description="Post visibility"
        )

    settings: LinkedInSettings = Field(default_factory=LinkedInSettings)


class HashnodeConfig(PlatformConfig):
    """Hashnode-specific configuration."""

    class HashnodeSettings(BaseModel):
        publication_id: Optional[str] = Field(
            default=None,
            description="Hashnode publication ID (from credentials if not set)"
        )
        enable_table_of_contents: bool = Field(
            default=True,
            description="Include table of contents"
        )

    settings: HashnodeSettings = Field(default_factory=HashnodeSettings)


class MediumConfig(PlatformConfig):
    """Medium-specific configuration."""

    class MediumSettings(BaseModel):
        publish_status: str = Field(
            default="draft",
            pattern="^(public|draft|unlisted)$",
            description="Publish status"
        )
        tags: list[str] = Field(
            default_factory=list,
            max_length=5,
            description="Article tags (max 5)"
        )

    settings: MediumSettings = Field(default_factory=MediumSettings)


class HackerNewsConfig(PlatformConfig):
    """Hacker News-specific configuration."""

    class HNSettings(BaseModel):
        submission_type: str = Field(
            default="show",
            pattern="^(show|link|ask)$",
            description="Submission type: 'show' (Show HN), 'link', or 'ask' (Ask HN)"
        )

    settings: HNSettings = Field(default_factory=HNSettings)


class ProductHuntConfig(PlatformConfig):
    """Product Hunt-specific configuration."""

    class PHSettings(BaseModel):
        tagline_max_length: int = Field(
            default=60,
            description="Maximum tagline length"
        )

    settings: PHSettings = Field(default_factory=PHSettings)


class LobstersConfig(PlatformConfig):
    """Lobsters-specific configuration."""

    class LobstersSettings(BaseModel):
        tags: list[str] = Field(
            default_factory=list,
            description="Lobsters tags"
        )

    settings: LobstersSettings = Field(default_factory=LobstersSettings)


class IndieHackersConfig(PlatformConfig):
    """IndieHackers-specific configuration."""

    class IHSettings(BaseModel):
        group: Optional[str] = Field(
            default=None,
            description="IndieHackers group to post in"
        )

    settings: IHSettings = Field(default_factory=IHSettings)
```

---

## 3. CultureProfile

Platform culture guide loaded from YAML files. Used to instruct the LLM on tone, style, and anti-patterns.

**Maps to**: FR-021, FR-022, US-002, AC-002

```python
from pydantic import BaseModel, Field


class CultureExample(BaseModel):
    """A real example of a well-received post on the platform."""
    title: str = Field(description="Post title")
    excerpt: str = Field(description="First ~200 chars of post body")
    why_it_works: str = Field(description="Why this post was well-received")


class AntiPattern(BaseModel):
    """Something that gets downvoted or flagged on the platform."""
    pattern: str = Field(description="The anti-pattern description")
    example: str = Field(description="Example of what NOT to do")
    consequence: str = Field(description="What happens (downvoted, flagged, banned)")


class CultureProfile(BaseModel):
    """Platform culture guide for LLM content generation."""

    platform_name: str = Field(description="Platform identifier")
    display_name: str = Field(description="Human-readable platform name")

    # Audience
    audience_description: str = Field(
        description="Who uses this platform (2-3 sentences)"
    )
    audience_expertise: str = Field(
        description="Technical level: beginner, intermediate, advanced, mixed"
    )

    # Tone & Voice
    tone: str = Field(
        description="Primary tone: technical, casual, professional, storytelling, minimal"
    )
    voice_guidelines: list[str] = Field(
        description="Specific voice instructions (e.g., 'avoid hype words', 'use first person')"
    )

    # Formatting
    format_type: str = Field(
        description="Primary format: markdown, plain_text, html, thread"
    )
    title_guidelines: list[str] = Field(
        description="Rules for titles (e.g., 'factual, no clickbait', 'Show HN: prefix for launches')"
    )
    body_guidelines: list[str] = Field(
        description="Rules for body content"
    )
    max_length: int = Field(
        description="Maximum recommended content length in characters"
    )

    # Tags & Categories
    tag_conventions: list[str] = Field(
        default_factory=list,
        description="How tags work on this platform"
    )
    recommended_tags: list[str] = Field(
        default_factory=list,
        description="Common high-engagement tags"
    )

    # Examples
    good_examples: list[CultureExample] = Field(
        min_length=1,
        description="3-5 examples of well-received posts"
    )

    # Anti-patterns
    anti_patterns: list[AntiPattern] = Field(
        min_length=1,
        description="What to avoid on this platform"
    )

    # Self-promotion rules
    self_promotion_rules: list[str] = Field(
        description="Platform rules about self-promotion"
    )
    self_promotion_ratio: str | None = Field(
        default=None,
        description="Expected self-promo ratio (e.g., '10:1 for Reddit')"
    )

    # Optimal timing (optional)
    optimal_posting_times: list[str] = Field(
        default_factory=list,
        description="Best times to post (e.g., 'Tuesday 9am EST')"
    )

    # LLM prompt components
    system_prompt_addition: str = Field(
        default="",
        description="Additional system prompt text specific to this platform"
    )
```

---

## 4. GeneratedContent

Platform-specific content produced by the LLM, ready for publishing.

**Maps to**: FR-003, FR-004, FR-023

```python
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, HttpUrl


class ThreadTweet(BaseModel):
    """A single tweet in a Twitter thread."""
    text: str = Field(max_length=280, description="Tweet text")
    position: int = Field(ge=1, description="Position in thread (1-indexed)")


class GeneratedContent(BaseModel):
    """Platform-specific content generated by LLM, ready for publishing."""

    platform_name: str = Field(
        description="Target platform identifier"
    )

    # Content fields
    title: Optional[str] = Field(
        default=None,
        description="Post title (not all platforms use titles)"
    )
    body: str = Field(
        description="Main content body"
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Tags/categories for the post"
    )
    canonical_url: Optional[HttpUrl] = Field(
        default=None,
        description="Canonical URL for cross-posted content"
    )

    # Platform-specific metadata
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Platform-specific metadata (subreddit, flair, thread tweets, etc.)"
    )

    # Twitter-specific: thread support
    thread: Optional[list[ThreadTweet]] = Field(
        default=None,
        description="Thread tweets (Twitter only)"
    )

    # Reddit-specific
    subreddit: Optional[str] = Field(
        default=None,
        description="Target subreddit (Reddit only)"
    )
    post_type: Optional[str] = Field(
        default=None,
        description="Post type: text or link (Reddit only)"
    )

    # Formatting metadata
    format_type: str = Field(
        default="markdown",
        description="Content format: markdown, plain_text, html, thread"
    )
    char_count: int = Field(
        default=0,
        description="Total character count of content"
    )
    estimated_read_time_minutes: Optional[float] = Field(
        default=None,
        description="Estimated read time in minutes"
    )

    # Generation metadata
    generated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this content was generated"
    )
    llm_provider: str = Field(
        description="LLM provider used"
    )
    llm_model: str = Field(
        description="LLM model used"
    )
    culture_profile_version: Optional[str] = Field(
        default=None,
        description="Hash/version of the culture profile used"
    )

    def model_post_init(self, __context: Any) -> None:
        """Calculate char_count after initialization."""
        total = len(self.body)
        if self.title:
            total += len(self.title)
        if self.thread:
            total = sum(len(t.text) for t in self.thread)
        self.char_count = total
```

---

## 5. PublishResult

Result of a publish attempt to a single platform.

**Maps to**: FR-005, AC-003, AC-004

```python
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class PublishResult(BaseModel):
    """Result of publishing content to a single platform."""

    platform_name: str = Field(
        description="Platform that was published to"
    )
    success: bool = Field(
        description="Whether the publish was successful"
    )
    post_url: Optional[HttpUrl] = Field(
        default=None,
        description="URL of the published post (if successful)"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error description (if failed)"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Error code (e.g., '429', 'CAPTCHA', 'AUTH_FAILED')"
    )
    retryable: bool = Field(
        default=False,
        description="Whether this failure can be retried"
    )

    # Timing
    published_at: Optional[datetime] = Field(
        default=None,
        description="When the post was published"
    )
    duration_seconds: float = Field(
        default=0.0,
        description="How long the publish took"
    )

    # Additional metadata
    platform_post_id: Optional[str] = Field(
        default=None,
        description="Platform-specific post ID"
    )
    metadata: dict[str, str] = Field(
        default_factory=dict,
        description="Additional platform-specific result data"
    )
```

---

## 6. Campaign

A complete campaign: topic + generated content + publish results.

**Maps to**: FR-040, FR-041, FR-042, US-006, AC-007

```python
from datetime import datetime
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, Field, computed_field


class CampaignStatus(StrEnum):
    """Campaign lifecycle status."""
    DRAFT = "draft"           # Content generated but not published (dry-run)
    PUBLISHING = "publishing" # Currently publishing
    SUCCESS = "success"       # All platforms published successfully
    PARTIAL = "partial"       # Some platforms failed
    FAILED = "failed"         # All platforms failed


class Campaign(BaseModel):
    """A complete content distribution campaign."""

    # Identity
    campaign_id: str = Field(
        description="Unique campaign identifier (short hash)"
    )
    name: Optional[str] = Field(
        default=None,
        description="User-provided campaign name"
    )

    # Topic
    topic_knowledge: "TopicKnowledge" = Field(
        description="Parsed topic knowledge"
    )

    # Generated content per platform
    contents: dict[str, "GeneratedContent"] = Field(
        default_factory=dict,
        description="Generated content keyed by platform_name"
    )

    # Publish results per platform
    results: dict[str, "PublishResult"] = Field(
        default_factory=dict,
        description="Publish results keyed by platform_name"
    )

    # Configuration snapshot
    platforms_targeted: list[str] = Field(
        description="List of platform names targeted"
    )
    llm_provider: str = Field(
        description="LLM provider used for this campaign"
    )
    llm_model: str = Field(
        description="LLM model used for this campaign"
    )
    canonical_url: Optional[str] = Field(
        default=None,
        description="Canonical URL set for this campaign"
    )

    # Timestamps
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the campaign was created"
    )
    published_at: Optional[datetime] = Field(
        default=None,
        description="When publishing started"
    )
    completed_at: Optional[datetime] = Field(
        default=None,
        description="When publishing completed (or failed)"
    )

    # Status
    status: CampaignStatus = Field(
        default=CampaignStatus.DRAFT,
        description="Current campaign status"
    )
    dry_run: bool = Field(
        default=False,
        description="Whether this was a dry run"
    )

    @computed_field
    @property
    def success_count(self) -> int:
        """Number of platforms that published successfully."""
        return sum(1 for r in self.results.values() if r.success)

    @computed_field
    @property
    def failure_count(self) -> int:
        """Number of platforms that failed."""
        return sum(1 for r in self.results.values() if not r.success)

    @computed_field
    @property
    def total_platforms(self) -> int:
        """Total number of targeted platforms."""
        return len(self.platforms_targeted)

    @computed_field
    @property
    def failed_platforms(self) -> list[str]:
        """List of platform names that failed."""
        return [
            name for name, result in self.results.items()
            if not result.success
        ]

    @computed_field
    @property
    def successful_urls(self) -> dict[str, str]:
        """Map of platform name to published URL for successful publishes."""
        return {
            name: str(result.post_url)
            for name, result in self.results.items()
            if result.success and result.post_url
        }

    def get_file_name(self) -> str:
        """Generate a file name for this campaign."""
        date_str = self.created_at.strftime("%Y-%m-%d")
        safe_name = self.topic_knowledge.name.lower().replace(" ", "-")[:30]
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
```

---

## 7. Credentials

Schema for the encrypted credential store.

**Maps to**: FR-030, FR-031, FR-032, AC-005

```python
from typing import Optional

from pydantic import BaseModel, Field, SecretStr


class RedditCredentials(BaseModel):
    """Reddit OAuth2 credentials."""
    client_id: SecretStr
    client_secret: SecretStr
    username: str
    password: SecretStr


class DevtoCredentials(BaseModel):
    """Dev.to API credentials."""
    api_key: SecretStr


class TwitterCredentials(BaseModel):
    """Twitter/X OAuth 1.0a credentials."""
    api_key: SecretStr
    api_secret: SecretStr
    access_token: SecretStr
    access_secret: SecretStr


class LinkedInCredentials(BaseModel):
    """LinkedIn OAuth2 credentials."""
    access_token: SecretStr


class HashnodeCredentials(BaseModel):
    """Hashnode API credentials."""
    api_token: SecretStr
    publication_id: str


class MediumCredentials(BaseModel):
    """Medium integration credentials."""
    integration_token: SecretStr


class BrowserCredentials(BaseModel):
    """Generic browser-based platform credentials."""
    username: Optional[str] = None
    email: Optional[str] = None
    password: SecretStr


class CredentialStore(BaseModel):
    """Top-level credential store (encrypted at rest as JSON)."""

    reddit: Optional[RedditCredentials] = None
    devto: Optional[DevtoCredentials] = None
    twitter: Optional[TwitterCredentials] = None
    linkedin: Optional[LinkedInCredentials] = None
    hashnode: Optional[HashnodeCredentials] = None
    medium: Optional[MediumCredentials] = None
    hn: Optional[BrowserCredentials] = None
    producthunt: Optional[BrowserCredentials] = None
    lobsters: Optional[BrowserCredentials] = None
    indiehackers: Optional[BrowserCredentials] = None

    def get_platform(self, platform_name: str) -> Optional[BaseModel]:
        """Get credentials for a specific platform."""
        return getattr(self, platform_name, None)

    def set_platform(self, platform_name: str, credentials: BaseModel) -> None:
        """Set credentials for a specific platform."""
        setattr(self, platform_name, credentials)

    def has_platform(self, platform_name: str) -> bool:
        """Check if credentials exist for a platform."""
        return getattr(self, platform_name, None) is not None

    def configured_platforms(self) -> list[str]:
        """List all platforms with configured credentials."""
        return [
            field_name
            for field_name in self.model_fields
            if getattr(self, field_name) is not None
        ]
```

**Note on `SecretStr`**: Pydantic's `SecretStr` ensures that credential values are never accidentally printed, logged, or serialized to string. Accessing the actual value requires calling `.get_secret_value()`. This provides defense-in-depth against accidental credential exposure in logs, error messages, and terminal output.

---

## 8. Configuration Root Model

Top-level configuration file model.

**Maps to**: FR-013, FR-020

```python
from typing import Optional

from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    """LLM provider configuration."""

    provider: str = Field(
        default="claude",
        pattern="^(claude|ollama)$",
        description="LLM provider: 'claude' or 'ollama'"
    )
    model: str = Field(
        default="claude-sonnet-4-20250514",
        description="Model identifier"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Generation temperature"
    )
    max_tokens: int = Field(
        default=4096,
        ge=256,
        le=32768,
        description="Maximum tokens per generation"
    )
    ollama_host: str = Field(
        default="http://localhost:11434",
        description="Ollama server URL (only used when provider is 'ollama')"
    )


class PublishingConfig(BaseModel):
    """Publishing behavior configuration."""

    parallel: bool = Field(
        default=True,
        description="Publish to platforms in parallel"
    )
    max_browser_concurrency: int = Field(
        default=2,
        ge=1,
        le=4,
        description="Maximum concurrent browser adapters"
    )
    confirm_before_publish: bool = Field(
        default=True,
        description="Prompt for confirmation before publishing"
    )
    save_campaigns: bool = Field(
        default=True,
        description="Save campaign records after publishing"
    )
    headed_browser: bool = Field(
        default=False,
        description="Run browser adapters in headed mode"
    )


class AppConfig(BaseModel):
    """Root configuration model, loaded from config.yaml."""

    llm: LLMConfig = Field(
        default_factory=LLMConfig,
        description="LLM provider configuration"
    )
    publishing: PublishingConfig = Field(
        default_factory=PublishingConfig,
        description="Publishing behavior settings"
    )
    platforms: dict[str, PlatformConfig] = Field(
        default_factory=dict,
        description="Per-platform configuration"
    )
    default_canonical_url: Optional[str] = Field(
        default=None,
        description="Default canonical URL for all cross-posts"
    )
    data_dir: str = Field(
        default="~/.content-cannon",
        description="Data directory for campaigns, credentials, etc."
    )
```

---

## Model Relationships

```
AppConfig
├── LLMConfig
├── PublishingConfig
└── dict[str, PlatformConfig]
    ├── RedditConfig
    ├── DevtoConfig
    ├── TwitterConfig
    ├── LinkedInConfig
    ├── HashnodeConfig
    ├── MediumConfig
    ├── HackerNewsConfig
    ├── ProductHuntConfig
    ├── LobstersConfig
    └── IndieHackersConfig

Campaign
├── TopicKnowledge
├── dict[str, GeneratedContent]
│   └── GeneratedContent
│       └── list[ThreadTweet]  (Twitter only)
└── dict[str, PublishResult]

CredentialStore
├── RedditCredentials
├── DevtoCredentials
├── TwitterCredentials
├── LinkedInCredentials
├── HashnodeCredentials
├── MediumCredentials
└── BrowserCredentials (hn, producthunt, lobsters, indiehackers)

CultureProfile
├── list[CultureExample]
└── list[AntiPattern]
```

---

## Serialization

| Model | Serialized To | Location |
|---|---|---|
| `AppConfig` | YAML | `~/.content-cannon/config.yaml` |
| `CultureProfile` | YAML | `culture_profiles/{platform}.yaml` |
| `Campaign` | JSON | `~/.content-cannon/campaigns/{id}.json` |
| `CredentialStore` | Encrypted JSON | `~/.content-cannon/credentials.enc` |
| `TopicKnowledge` | Embedded in Campaign JSON | — |
| `GeneratedContent` | Embedded in Campaign JSON | — |
| `PublishResult` | Embedded in Campaign JSON | — |
