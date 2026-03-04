"""Tests for GeneratedContent model."""

from content_cannon.models.content import GeneratedContent, ThreadTweet


class TestThreadTweet:
    def test_valid_tweet(self) -> None:
        tweet = ThreadTweet(text="Hello world!", position=1)
        assert tweet.text == "Hello world!"
        assert tweet.position == 1

    def test_max_length_enforcement(self) -> None:
        import pytest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            ThreadTweet(text="x" * 281, position=1)


class TestGeneratedContent:
    def test_basic_content(self) -> None:
        content = GeneratedContent(
            platform_name="reddit",
            body="Test body content",
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert content.platform_name == "reddit"
        assert content.char_count > 0
        assert content.format_type == "markdown"

    def test_char_count_calculation(self) -> None:
        content = GeneratedContent(
            platform_name="devto",
            title="Test Title",
            body="Test Body",
            llm_provider="mock",
            llm_model="mock-model",
        )
        expected = len("Test Title") + len("Test Body")
        assert content.char_count == expected

    def test_thread_char_count(self) -> None:
        thread = [
            ThreadTweet(text="First tweet", position=1),
            ThreadTweet(text="Second tweet", position=2),
        ]
        content = GeneratedContent(
            platform_name="twitter",
            body="First tweet",
            thread=thread,
            llm_provider="mock",
            llm_model="mock-model",
        )
        expected = len("First tweet") + len("Second tweet")
        assert content.char_count == expected

    def test_read_time_calculation(self) -> None:
        content = GeneratedContent(
            platform_name="devto",
            body="x" * 5000,
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert content.estimated_read_time_minutes is not None
        assert content.estimated_read_time_minutes > 0

    def test_reddit_specific_fields(self) -> None:
        content = GeneratedContent(
            platform_name="reddit",
            body="Test",
            subreddit="programming",
            post_type="text",
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert content.subreddit == "programming"
        assert content.post_type == "text"
