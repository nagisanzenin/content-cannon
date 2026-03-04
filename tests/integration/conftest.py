"""Shared fixtures for QA integration tests.

These tests import from the content_cannon package installed in the venv at:
  /Users/quanduong/content-cannon/Claude-Production-Grade-Suite/software-engineer/services/content-cannon/.venv/

Run with:
  cd /Users/quanduong/content-cannon/Claude-Production-Grade-Suite/software-engineer/services/content-cannon
  source .venv/bin/activate
  python -m pytest /Users/quanduong/content-cannon/Claude-Production-Grade-Suite/qa-engineer/integration/ -v --tb=short
"""

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pytest

from content_cannon.llm.base import LLMProvider
from content_cannon.models.config import AppConfig, LLMConfig, PublishingConfig
from content_cannon.models.content import GeneratedContent
from content_cannon.models.credentials import CredentialStore
from content_cannon.models.platform_config import PlatformConfig
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


class MockLLMProvider(LLMProvider):
    """Configurable mock LLM provider for integration tests."""

    provider_name = "mock"

    def __init__(self, responses: Optional[dict[str, str]] = None) -> None:
        self.responses = responses or {}
        self.calls: list[dict] = []
        self._default_extraction_response = json.dumps({
            "name": "Test Project",
            "one_liner": "A test project for integration testing",
            "description": "This is a comprehensive test project.\n\nIt validates integration scenarios.",
            "key_facts": ["Written in Python", "Uses Pydantic models", "Supports 10 platforms"],
            "features": ["Parallel publishing", "Culture-aware generation", "Encrypted credentials"],
            "value_propositions": ["Saves time", "Native-feeling content"],
            "target_audience": ["Python developers", "Content creators"],
            "tech_stack": ["Python", "Click", "Pydantic"],
            "category": "opensource",
        })
        self._default_generation_response = json.dumps({
            "title": "Test Project - A Python Tool for Content Distribution",
            "body": "I built Test Project to automate cross-platform content distribution.\n\n"
                    "Key features:\n- Parallel publishing\n- Culture-aware content\n- Encrypted credentials\n\n"
                    "Check it out and let me know what you think!",
            "tags": ["python", "opensource", "automation"],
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

        # Distinguish between extraction and generation prompts
        if "extract" in system_prompt.lower() or "research" in system_prompt.lower():
            return self._default_extraction_response
        return self._default_generation_response

    async def is_available(self) -> bool:
        return True

    def get_model_name(self) -> str:
        return "mock-model-v1"


@pytest.fixture
def mock_llm() -> MockLLMProvider:
    """Create a mock LLM provider."""
    return MockLLMProvider()


@pytest.fixture
def sample_topic_knowledge() -> TopicKnowledge:
    """Standard topic knowledge for testing."""
    return TopicKnowledge(
        raw_input="https://github.com/test/content-cannon",
        input_type=TopicInputType.URL,
        source_url="https://github.com/test/content-cannon",
        name="Content Cannon",
        one_liner="Cross-platform content distribution from your terminal",
        description=(
            "Content Cannon automates publishing to 10+ platforms.\n\n"
            "It generates culture-aware content for each platform."
        ),
        key_facts=["Written in Python", "10+ platform adapters", "Encrypted credentials"],
        features=["Parallel publishing", "Culture profiles", "Campaign management"],
        value_propositions=["Save hours of manual posting", "Native-feeling content"],
        target_audience=["Developers", "Content creators"],
        tech_stack=["Python", "Click", "Pydantic", "Playwright"],
        category="opensource",
        extracted_at=datetime.now(timezone.utc),
        llm_provider="mock",
        llm_model="mock-model-v1",
    )


@pytest.fixture
def temp_dir():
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
