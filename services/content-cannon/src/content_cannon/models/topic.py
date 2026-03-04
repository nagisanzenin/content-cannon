"""Topic knowledge models."""

from datetime import datetime, timezone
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
    raw_input: str = Field(description="Original topic input as provided by user")
    input_type: TopicInputType = Field(
        description="How the topic was provided (url, file, text)"
    )
    source_url: Optional[HttpUrl] = Field(
        default=None, description="Source URL if input was a URL"
    )

    # Extracted knowledge
    name: str = Field(
        description="Short name/title for the topic (e.g., project name)"
    )
    one_liner: str = Field(
        max_length=280, description="One-sentence description suitable for a tweet"
    )
    description: str = Field(description="2-3 paragraph detailed description")
    key_facts: list[str] = Field(
        min_length=1, description="Key facts about the topic (3-10 items)"
    )
    features: list[str] = Field(
        default_factory=list, description="Notable features or capabilities"
    )
    value_propositions: list[str] = Field(
        min_length=1, description="Why someone should care about this (2-5 items)"
    )
    target_audience: list[str] = Field(
        description="Who this is for (e.g., 'Python developers', 'DevOps engineers')"
    )
    tech_stack: list[str] = Field(
        default_factory=list,
        description="Technologies used (e.g., 'Rust', 'PostgreSQL', 'React')",
    )
    related_urls: list[HttpUrl] = Field(
        default_factory=list,
        description="URLs related to the topic (docs, demo, repo)",
    )
    category: str = Field(
        description="Category: opensource, product, blogpost, tutorial, announcement"
    )

    # Metadata
    extracted_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When this knowledge was extracted",
    )
    llm_provider: str = Field(
        description="Which LLM provider was used for extraction"
    )
    llm_model: str = Field(description="Which model was used for extraction")
