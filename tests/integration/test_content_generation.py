"""Integration tests for content generation with mock LLM.

Validates:
- Content generator produces GeneratedContent for each platform type
- Culture profiles are loaded (or defaults created) for each platform
- Platform-specific metadata is applied (Reddit subreddits, Twitter threads, etc.)
- LLM prompts include culture profile information
- Thread splitting works for Twitter
- Content generation failures are handled gracefully
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pytest

from content_cannon.core.content_generator import ContentGenerator
from content_cannon.llm.base import LLMProvider
from content_cannon.models.content import GeneratedContent, ThreadTweet
from content_cannon.models.platform_config import (
    DevtoConfig,
    PlatformConfig,
    RedditConfig,
    TwitterConfig,
)
from content_cannon.models.topic import TopicInputType, TopicKnowledge

from conftest import MockLLMProvider


def _make_topic() -> TopicKnowledge:
    """Create a standard TopicKnowledge for testing."""
    return TopicKnowledge(
        raw_input="My awesome project",
        input_type=TopicInputType.TEXT,
        name="Awesome Project",
        one_liner="A tool that makes developers productive",
        description="Awesome Project automates repetitive tasks.\n\nIt integrates with CI/CD.",
        key_facts=["Written in Python", "Open source", "10k GitHub stars"],
        features=["Auto-deploy", "Smart caching", "Plugin system"],
        value_propositions=["Save 5 hours/week", "Zero config required"],
        target_audience=["Backend developers", "DevOps engineers"],
        tech_stack=["Python", "Redis", "Docker"],
        category="opensource",
        extracted_at=datetime.now(timezone.utc),
        llm_provider="mock",
        llm_model="mock-model-v1",
    )


class TestContentGenerationPerPlatform:
    """Tests that content is generated correctly for each platform."""

    @pytest.mark.asyncio
    async def test_generate_reddit_content(self):
        """Reddit content should have title, body, subreddit, and post_type."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        config = RedditConfig(
            enabled=True,
            settings=RedditConfig.RedditSettings(
                subreddits=["python", "programming"],
                post_type="text",
            ),
        )

        content = await gen.generate_content(
            topic=topic,
            platform_name="reddit",
            platform_config=config,
        )

        assert content.platform_name == "reddit"
        assert content.body is not None
        assert len(content.body) > 0
        assert content.subreddit == "python"
        assert content.post_type == "text"
        assert content.llm_provider == "mock"
        assert content.llm_model == "mock-model-v1"

    @pytest.mark.asyncio
    async def test_generate_devto_content(self):
        """Dev.to content should have title, body, and tags."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        config = DevtoConfig(
            enabled=True,
            settings=DevtoConfig.DevtoSettings(tags=["python", "opensource"]),
        )

        content = await gen.generate_content(
            topic=topic,
            platform_name="devto",
            platform_config=config,
        )

        assert content.platform_name == "devto"
        assert content.title is not None
        assert content.body is not None

    @pytest.mark.asyncio
    async def test_generate_twitter_thread(self):
        """Twitter content >280 chars should be split into a thread."""
        # Create a response that produces long body text
        long_body = "A" * 300 + "\n\n" + "B" * 300
        response = json.dumps({
            "title": None,
            "body": long_body,
            "tags": ["python"],
        })
        llm = MockLLMProvider(responses={"twitter": response})
        gen = ContentGenerator(llm)
        topic = _make_topic()

        config = TwitterConfig(
            enabled=True,
            settings=TwitterConfig.TwitterSettings(thread=True),
        )

        content = await gen.generate_content(
            topic=topic,
            platform_name="twitter",
            platform_config=config,
        )

        assert content.platform_name == "twitter"
        # With body >280 chars, thread should be generated
        assert content.thread is not None
        assert len(content.thread) >= 2
        for tweet in content.thread:
            assert len(tweet.text) <= 280

    @pytest.mark.asyncio
    async def test_generate_content_for_generic_platform(self):
        """A generic platform (no specific config type) should still work."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        config = PlatformConfig(enabled=True)

        content = await gen.generate_content(
            topic=topic,
            platform_name="linkedin",
            platform_config=config,
        )

        assert content.platform_name == "linkedin"
        assert content.body is not None

    @pytest.mark.asyncio
    async def test_canonical_url_passed_through(self):
        """Canonical URL should appear in the generated content."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        config = PlatformConfig(enabled=True, canonical_url_enabled=True)

        content = await gen.generate_content(
            topic=topic,
            platform_name="devto",
            platform_config=config,
            canonical_url="https://example.com/my-post",
        )

        assert content.canonical_url is not None
        assert str(content.canonical_url) == "https://example.com/my-post"

    @pytest.mark.asyncio
    async def test_tone_override_included_in_prompt(self):
        """Platform tone_override should be added to the system prompt."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        config = PlatformConfig(
            enabled=True,
            tone_override="Extra casual and humorous",
        )

        await gen.generate_content(
            topic=topic,
            platform_name="devto",
            platform_config=config,
        )

        # Check that the system prompt included the tone override
        assert len(llm.calls) == 1
        system_prompt = llm.calls[0]["system_prompt"]
        assert "Extra casual and humorous" in system_prompt


class TestContentGenerationAllPlatforms:
    """Tests for generate_all across multiple platforms."""

    @pytest.mark.asyncio
    async def test_generate_all_for_multiple_platforms(self):
        """generate_all should produce content for each enabled platform."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        platforms = {
            "reddit": RedditConfig(enabled=True),
            "devto": DevtoConfig(enabled=True),
            "twitter": TwitterConfig(enabled=True),
            "linkedin": PlatformConfig(enabled=True),
        }

        contents = await gen.generate_all(
            topic=topic,
            platforms=platforms,
        )

        assert len(contents) == 4
        assert "reddit" in contents
        assert "devto" in contents
        assert "twitter" in contents
        assert "linkedin" in contents

        for name, content in contents.items():
            assert content.platform_name == name
            assert content.llm_provider == "mock"

    @pytest.mark.asyncio
    async def test_generate_all_skips_disabled(self):
        """generate_all should skip disabled platforms."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        platforms = {
            "reddit": PlatformConfig(enabled=True),
            "devto": PlatformConfig(enabled=False),
        }

        contents = await gen.generate_all(topic=topic, platforms=platforms)

        assert "reddit" in contents
        assert "devto" not in contents

    @pytest.mark.asyncio
    async def test_generate_all_handles_llm_failure(self):
        """LLM failure for one platform should not block others."""

        class FailingLLM(MockLLMProvider):
            async def generate(self, system_prompt, user_prompt, max_tokens=4096, temperature=0.7):
                if "devto" in system_prompt.lower() or "dev.to" in system_prompt.lower():
                    raise Exception("LLM failure for devto")
                return await super().generate(system_prompt, user_prompt, max_tokens, temperature)

        llm = FailingLLM()
        gen = ContentGenerator(llm)
        topic = _make_topic()

        platforms = {
            "reddit": PlatformConfig(enabled=True),
            "devto": PlatformConfig(enabled=True),
        }

        contents = await gen.generate_all(topic=topic, platforms=platforms)

        assert "reddit" in contents
        assert "devto" in contents
        # devto should have an error-placeholder body
        assert "failed" in contents["devto"].body.lower() or contents["devto"].body.startswith("[")


class TestCultureProfileLoading:
    """Tests for culture profile loading in the content generator."""

    @pytest.mark.asyncio
    async def test_culture_profile_fallback_to_default(self):
        """Unknown platform should get a default culture profile."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)

        profile = gen.load_culture_profile("nonexistent_platform")
        assert profile.platform_name == "nonexistent_platform"
        assert profile.tone == "professional"
        assert profile.max_length == 5000

    @pytest.mark.asyncio
    async def test_culture_profile_caching(self):
        """Culture profiles should be cached after first load."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)

        profile1 = gen.load_culture_profile("test_platform")
        profile2 = gen.load_culture_profile("test_platform")

        # Same object reference means caching works
        assert profile1 is profile2


class TestThreadSplitting:
    """Tests for the Twitter thread splitting algorithm."""

    def test_short_text_no_split(self):
        """Text under 280 chars should not be split."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)

        tweets = gen._split_into_thread("Short text", max_len=280)
        assert len(tweets) == 1
        assert tweets[0].text == "Short text"
        assert tweets[0].position == 1

    def test_long_text_splits_on_paragraphs(self):
        """Long text should split on paragraph boundaries."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)

        text = ("Paragraph one about a topic." + "\n\n" +
                "Paragraph two with more details." + "\n\n" +
                "Paragraph three conclusion.")

        tweets = gen._split_into_thread(text, max_len=50)
        assert len(tweets) >= 2
        for i, tweet in enumerate(tweets):
            assert tweet.position == i + 1
            assert len(tweet.text) <= 50

    def test_thread_positions_sequential(self):
        """Thread tweet positions should be sequential starting at 1."""
        llm = MockLLMProvider()
        gen = ContentGenerator(llm)

        text = "\n\n".join([f"Paragraph {i} with some content." for i in range(5)])
        tweets = gen._split_into_thread(text, max_len=50)

        for i, tweet in enumerate(tweets):
            assert tweet.position == i + 1
