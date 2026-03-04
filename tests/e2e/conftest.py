"""Shared fixtures for acceptance tests (AC-001 through AC-010).

These tests use mocks for all external APIs to validate acceptance criteria
without requiring real credentials or network access.
"""

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock

import pytest

from content_cannon.adapters.base import APIAdapter, BrowserAdapter
from content_cannon.llm.base import LLMProvider
from content_cannon.models.config import AppConfig, LLMConfig, PublishingConfig
from content_cannon.models.content import GeneratedContent
from content_cannon.models.credentials import CredentialStore, DevtoCredentials, RedditCredentials
from content_cannon.models.platform_config import PlatformConfig
from content_cannon.models.publish import PublishResult
from content_cannon.models.topic import TopicInputType, TopicKnowledge


class MockLLMProvider(LLMProvider):
    """Mock LLM that returns configurable responses for acceptance testing."""

    provider_name = "mock"

    def __init__(self, responses: Optional[dict[str, str]] = None) -> None:
        self.responses = responses or {}
        self.calls: list[dict] = []

        self._extraction_response = json.dumps({
            "name": "Content Cannon",
            "one_liner": "Cross-platform content distribution from your terminal",
            "description": (
                "Content Cannon is a CLI tool that automates publishing to 10+ platforms.\n\n"
                "It generates culture-aware content for each platform, respecting tone, "
                "formatting, and anti-shill rules."
            ),
            "key_facts": [
                "Written in Python",
                "Supports 10+ platforms",
                "Encrypted credential storage",
                "Culture-aware content generation",
            ],
            "features": [
                "Parallel publishing",
                "Platform culture profiles",
                "Campaign management",
                "Dry-run mode",
                "Plugin system for new adapters",
            ],
            "value_propositions": [
                "Save hours of manual posting across platforms",
                "Content that feels native to each platform",
                "Fully local with no cloud dependencies",
            ],
            "target_audience": [
                "Developers launching open-source projects",
                "Content creators seeking broad reach",
                "DevRel professionals",
            ],
            "tech_stack": ["Python", "Click", "Pydantic", "Playwright"],
            "category": "opensource",
        })

    def _platform_response(self, platform_name: str) -> str:
        """Generate platform-specific content response."""
        return json.dumps({
            "title": f"Content Cannon - Automate your {platform_name} posts",
            "body": (
                f"I built Content Cannon to solve cross-platform publishing.\n\n"
                f"It generates culture-aware content for {platform_name} and 9 other platforms.\n\n"
                f"Key features:\n- Parallel publishing\n- Culture profiles\n- Encrypted credentials\n\n"
                f"What do you think?"
            ),
            "tags": ["python", "opensource", "cli", "automation"],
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
        for key, response in self.responses.items():
            if key in user_prompt or key in system_prompt:
                return response

        if "extract" in system_prompt.lower() or "research" in system_prompt.lower():
            return self._extraction_response

        # Detect platform from prompt
        for platform in ["reddit", "devto", "twitter", "linkedin", "hashnode",
                         "medium", "hn", "producthunt", "lobsters", "indiehackers"]:
            if platform in user_prompt.lower():
                return self._platform_response(platform)

        return self._platform_response("generic")

    async def is_available(self) -> bool:
        return True

    def get_model_name(self) -> str:
        return "mock-acceptance-model"


class MockAPIAdapter(APIAdapter):
    """Mock API adapter for acceptance testing."""

    def __init__(self, platform_name: str = "mock", success: bool = True):
        self.platform_name = platform_name
        self.display_name = platform_name.title()
        self._success = success
        self._authenticated = False

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        self._authenticated = True

    async def validate_credentials(self) -> bool:
        return self._authenticated

    async def publish(self, content: GeneratedContent) -> PublishResult:
        if self._success:
            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url=f"https://{self.platform_name}.com/post/acceptance-test-123",
                platform_post_id="acceptance-test-123",
                published_at=datetime.now(timezone.utc),
                duration_seconds=0.5,
            )
        return PublishResult(
            platform_name=self.platform_name,
            success=False,
            error_message="Mock failure for testing",
            error_code="MOCK_FAILURE",
            retryable=True,
        )

    def preview(self, content: GeneratedContent) -> str:
        return f"[{self.platform_name}] {content.title}\n{content.body[:200]}"


class MockBrowserAdapter(BrowserAdapter):
    """Mock browser adapter for acceptance testing."""

    def __init__(self, platform_name: str = "mock_browser", success: bool = True):
        self.platform_name = platform_name
        self.display_name = platform_name.title()
        self._success = success

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        pass

    async def validate_credentials(self) -> bool:
        return True

    async def publish(self, content: GeneratedContent) -> PublishResult:
        if self._success:
            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url=f"https://{self.platform_name}.com/post/browser-123",
                platform_post_id="browser-123",
                published_at=datetime.now(timezone.utc),
                duration_seconds=2.0,
            )
        return PublishResult(
            platform_name=self.platform_name,
            success=False,
            error_message="Browser automation failure",
            error_code="BROWSER_FAILED",
            retryable=True,
        )

    def preview(self, content: GeneratedContent) -> str:
        return f"[{self.platform_name}] {content.body[:200]}"


@pytest.fixture
def mock_llm() -> MockLLMProvider:
    return MockLLMProvider()


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_config_dir(temp_dir: Path) -> Path:
    config_dir = temp_dir / ".content-cannon"
    config_dir.mkdir()
    (config_dir / "campaigns").mkdir()
    (config_dir / "browser_state").mkdir()
    return config_dir
