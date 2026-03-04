"""Tests for topic parser."""

import pytest

from content_cannon.core.topic_parser import TopicParser
from content_cannon.models.topic import TopicInputType


class TestTopicParser:
    def test_detect_url(self, mock_llm) -> None:
        parser = TopicParser(mock_llm)
        assert parser.detect_input_type("https://github.com/user/repo") == TopicInputType.URL
        assert parser.detect_input_type("http://example.com") == TopicInputType.URL

    def test_detect_text(self, mock_llm) -> None:
        parser = TopicParser(mock_llm)
        assert parser.detect_input_type("My new CLI tool for testing") == TopicInputType.TEXT
        assert parser.detect_input_type("A project about Python") == TopicInputType.TEXT

    @pytest.mark.asyncio
    async def test_parse_text_topic(self, mock_llm) -> None:
        parser = TopicParser(mock_llm)
        result = await parser.parse("My new CLI tool for testing automation")

        assert result.name == "Test Project"
        assert result.input_type == TopicInputType.TEXT
        assert result.llm_provider == "mock"
        assert len(result.key_facts) > 0

    @pytest.mark.asyncio
    async def test_parse_records_llm_calls(self, mock_llm) -> None:
        parser = TopicParser(mock_llm)
        await parser.parse("My project")

        assert len(mock_llm.calls) == 1
        assert "text" in mock_llm.calls[0]["user_prompt"].lower()
