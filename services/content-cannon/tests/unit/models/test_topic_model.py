"""Tests for TopicKnowledge model."""

import pytest
from pydantic import ValidationError

from content_cannon.models.topic import TopicInputType, TopicKnowledge


class TestTopicInputType:
    def test_url_type(self) -> None:
        assert TopicInputType.URL == "url"

    def test_file_type(self) -> None:
        assert TopicInputType.FILE == "file"

    def test_text_type(self) -> None:
        assert TopicInputType.TEXT == "text"


class TestTopicKnowledge:
    def test_valid_topic(self) -> None:
        topic = TopicKnowledge(
            raw_input="test input",
            input_type=TopicInputType.TEXT,
            name="Test",
            one_liner="A test topic",
            description="This is a test.",
            key_facts=["Fact 1"],
            value_propositions=["Value 1"],
            target_audience=["Developers"],
            category="opensource",
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert topic.name == "Test"
        assert topic.input_type == TopicInputType.TEXT

    def test_url_topic(self) -> None:
        topic = TopicKnowledge(
            raw_input="https://example.com",
            input_type=TopicInputType.URL,
            source_url="https://example.com",
            name="Example",
            one_liner="An example",
            description="Example description",
            key_facts=["Fact"],
            value_propositions=["Value"],
            target_audience=["Users"],
            category="product",
            llm_provider="mock",
            llm_model="mock-model",
        )
        assert str(topic.source_url) == "https://example.com/"

    def test_one_liner_max_length(self) -> None:
        with pytest.raises(ValidationError):
            TopicKnowledge(
                raw_input="test",
                input_type=TopicInputType.TEXT,
                name="Test",
                one_liner="x" * 281,  # Over 280 char limit
                description="Test",
                key_facts=["Fact"],
                value_propositions=["Value"],
                target_audience=["Users"],
                category="opensource",
                llm_provider="mock",
                llm_model="mock-model",
            )

    def test_empty_key_facts_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TopicKnowledge(
                raw_input="test",
                input_type=TopicInputType.TEXT,
                name="Test",
                one_liner="Test",
                description="Test",
                key_facts=[],  # min_length=1
                value_propositions=["Value"],
                target_audience=["Users"],
                category="opensource",
                llm_provider="mock",
                llm_model="mock-model",
            )
