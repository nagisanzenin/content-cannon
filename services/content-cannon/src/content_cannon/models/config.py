"""Application configuration models."""

from typing import Optional

from pydantic import BaseModel, Field

from content_cannon.models.platform_config import PlatformConfig


class LLMConfig(BaseModel):
    """LLM provider configuration."""

    provider: str = Field(
        default="claude",
        pattern="^(claude|ollama)$",
        description="LLM provider: 'claude' or 'ollama'",
    )
    model: str = Field(
        default="claude-sonnet-4-20250514",
        description="Model identifier",
    )
    temperature: float = Field(
        default=0.7, ge=0.0, le=2.0, description="Generation temperature"
    )
    max_tokens: int = Field(
        default=4096,
        ge=256,
        le=32768,
        description="Maximum tokens per generation",
    )
    ollama_host: str = Field(
        default="http://localhost:11434",
        description="Ollama server URL (only used when provider is 'ollama')",
    )


class PublishingConfig(BaseModel):
    """Publishing behavior configuration."""

    parallel: bool = Field(
        default=True, description="Publish to platforms in parallel"
    )
    max_browser_concurrency: int = Field(
        default=2,
        ge=1,
        le=4,
        description="Maximum concurrent browser adapters",
    )
    confirm_before_publish: bool = Field(
        default=True, description="Prompt for confirmation before publishing"
    )
    save_campaigns: bool = Field(
        default=True, description="Save campaign records after publishing"
    )
    headed_browser: bool = Field(
        default=False, description="Run browser adapters in headed mode"
    )


class AppConfig(BaseModel):
    """Root configuration model, loaded from config.yaml."""

    llm: LLMConfig = Field(
        default_factory=LLMConfig, description="LLM provider configuration"
    )
    publishing: PublishingConfig = Field(
        default_factory=PublishingConfig,
        description="Publishing behavior settings",
    )
    platforms: dict[str, PlatformConfig] = Field(
        default_factory=dict, description="Per-platform configuration"
    )
    default_canonical_url: Optional[str] = Field(
        default=None,
        description="Default canonical URL for all cross-posts",
    )
    data_dir: str = Field(
        default="~/.content-cannon",
        description="Data directory for campaigns, credentials, etc.",
    )
