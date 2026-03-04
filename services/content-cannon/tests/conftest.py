"""Shared test fixtures for Content Cannon tests."""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncIterator, Optional
from unittest.mock import AsyncMock

import pytest

from content_cannon.llm.base import LLMProvider
from content_cannon.models.config import AppConfig, LLMConfig, PublishingConfig
from content_cannon.models.content import GeneratedContent
from content_cannon.models.credentials import CredentialStore
from content_cannon.models.platform_config import PlatformConfig
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for testing."""

    provider_name = "mock"

    def __init__(self, responses: Optional[dict[str, str]] = None) -> None:
        self.responses = responses or {}
        self.calls: list[dict] = []
        self._default_response = json.dumps({
            "name": "Test Project",
            "one_liner": "A test project for testing",
            "description": "This is a test project used for unit testing.",
            "key_facts": ["Fact 1", "Fact 2", "Fact 3"],
            "features": ["Feature 1", "Feature 2"],
            "value_propositions": ["Value 1", "Value 2"],
            "target_audience": ["Developers"],
            "tech_stack": ["Python"],
            "category": "opensource",
        })

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        self.calls.append({
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
        })
        # Check for specific response patterns
        for key, response in self.responses.items():
            if key in user_prompt or key in system_prompt:
                return response
        return self._default_response

    async def is_available(self) -> bool:
        return True

    def get_model_name(self) -> str:
        return "mock-model"


@pytest.fixture
def mock_llm() -> MockLLMProvider:
    """Create a mock LLM provider."""
    return MockLLMProvider()


@pytest.fixture
def sample_topic_knowledge() -> TopicKnowledge:
    """Create a sample TopicKnowledge for testing."""
    return TopicKnowledge(
        raw_input="https://github.com/user/test-project",
        input_type=TopicInputType.URL,
        source_url="https://github.com/user/test-project",
        name="Test Project",
        one_liner="A powerful CLI tool for automated testing",
        description="Test Project is a comprehensive testing framework that automates "
                    "unit tests, integration tests, and end-to-end tests.\n\n"
                    "It supports multiple languages and integrates with CI/CD pipelines.",
        key_facts=[
            "Written in Python",
            "Supports 5 testing frameworks",
            "10x faster than manual testing",
        ],
        features=[
            "Parallel test execution",
            "Automatic test discovery",
            "Rich reporting",
        ],
        value_propositions=[
            "Save hours of manual testing time",
            "Catch bugs before production",
        ],
        target_audience=["Python developers", "QA engineers"],
        tech_stack=["Python", "pytest", "asyncio"],
        category="opensource",
        extracted_at=datetime.now(timezone.utc),
        llm_provider="mock",
        llm_model="mock-model",
    )


@pytest.fixture
def sample_content() -> GeneratedContent:
    """Create a sample GeneratedContent for testing."""
    return GeneratedContent(
        platform_name="reddit",
        title="Test Project - A powerful CLI tool for automated testing",
        body="I built Test Project, a testing framework that automates your test suite.\n\n"
             "Key features:\n- Parallel execution\n- Auto-discovery\n- Rich reports\n\n"
             "What do you think?",
        tags=["python", "testing", "opensource"],
        format_type="markdown",
        llm_provider="mock",
        llm_model="mock-model",
        subreddit="programming",
        post_type="text",
    )


@pytest.fixture
def sample_publish_result() -> PublishResult:
    """Create a sample PublishResult for testing."""
    return PublishResult(
        platform_name="reddit",
        success=True,
        post_url="https://reddit.com/r/programming/comments/abc123",
        published_at=datetime.now(timezone.utc),
        duration_seconds=2.5,
        platform_post_id="abc123",
    )


@pytest.fixture
def sample_config() -> AppConfig:
    """Create a sample AppConfig for testing."""
    return AppConfig(
        llm=LLMConfig(
            provider="claude",
            model="claude-sonnet-4-20250514",
            temperature=0.7,
            max_tokens=4096,
        ),
        publishing=PublishingConfig(
            parallel=True,
            max_browser_concurrency=2,
            confirm_before_publish=False,
            save_campaigns=False,
        ),
        platforms={
            "reddit": PlatformConfig(enabled=True),
            "devto": PlatformConfig(enabled=True),
            "twitter": PlatformConfig(enabled=False),
        },
    )


@pytest.fixture
def temp_dir() -> Path:
    """Create a temporary directory for test data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_config_dir(temp_dir: Path) -> Path:
    """Create a temporary config directory structure."""
    config_dir = temp_dir / ".content-cannon"
    config_dir.mkdir()
    (config_dir / "campaigns").mkdir()
    (config_dir / "browser_state").mkdir()
    return config_dir
