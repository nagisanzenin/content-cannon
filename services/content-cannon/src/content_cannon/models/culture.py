"""Culture profile models for platform-specific content generation."""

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
    consequence: str = Field(
        description="What happens (downvoted, flagged, banned)"
    )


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
        description="Specific voice instructions"
    )

    # Formatting
    format_type: str = Field(
        description="Primary format: markdown, plain_text, html, thread"
    )
    title_guidelines: list[str] = Field(description="Rules for titles")
    body_guidelines: list[str] = Field(description="Rules for body content")
    max_length: int = Field(
        description="Maximum recommended content length in characters"
    )

    # Tags & Categories
    tag_conventions: list[str] = Field(
        default_factory=list, description="How tags work on this platform"
    )
    recommended_tags: list[str] = Field(
        default_factory=list, description="Common high-engagement tags"
    )

    # Examples
    good_examples: list[CultureExample] = Field(
        min_length=1, description="3-5 examples of well-received posts"
    )

    # Anti-patterns
    anti_patterns: list[AntiPattern] = Field(
        min_length=1, description="What to avoid on this platform"
    )

    # Self-promotion rules
    self_promotion_rules: list[str] = Field(
        description="Platform rules about self-promotion"
    )
    self_promotion_ratio: str | None = Field(
        default=None, description="Expected self-promo ratio"
    )

    # Optimal timing (optional)
    optimal_posting_times: list[str] = Field(
        default_factory=list, description="Best times to post"
    )

    # LLM prompt components
    system_prompt_addition: str = Field(
        default="",
        description="Additional system prompt text specific to this platform",
    )
