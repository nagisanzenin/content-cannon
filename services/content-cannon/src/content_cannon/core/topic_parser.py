"""Topic input parsing: URL, file, text -> TopicKnowledge."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx

from content_cannon.exceptions import InputError, LLMError
from content_cannon.llm.base import LLMProvider
from content_cannon.llm.prompts import (
    build_extraction_system_prompt,
    build_extraction_user_prompt,
)
from content_cannon.models.topic import TopicInputType, TopicKnowledge


class TopicParser:
    """Parses topic input (URL, file, text) into structured TopicKnowledge."""

    def __init__(self, llm_provider: LLMProvider) -> None:
        self.llm = llm_provider

    def detect_input_type(self, topic: str) -> TopicInputType:
        """Detect whether the topic input is a URL, file path, or free text.

        Args:
            topic: Raw topic input string.

        Returns:
            The detected TopicInputType.
        """
        # URL detection
        if re.match(r"^https?://", topic.strip()):
            return TopicInputType.URL

        # File path detection
        path = Path(topic.strip())
        if path.exists() and path.is_file():
            return TopicInputType.FILE

        # Also check for common file path patterns
        if topic.strip().startswith(("./", "/", "~/")):
            expanded = Path(topic.strip()).expanduser()
            if expanded.exists() and expanded.is_file():
                return TopicInputType.FILE

        return TopicInputType.TEXT

    async def fetch_url_content(self, url: str) -> str:
        """Fetch content from a URL for analysis.

        Args:
            url: The URL to fetch.

        Returns:
            The fetched text content.

        Raises:
            InputError: If the URL cannot be fetched.
        """
        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=30.0,
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                content_type = response.headers.get("content-type", "")

                if "text/html" in content_type:
                    # Extract text from HTML (simple extraction)
                    html = response.text
                    # Remove script and style tags
                    html = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL)
                    html = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL)
                    # Remove HTML tags
                    text = re.sub(r"<[^>]+>", " ", html)
                    # Clean up whitespace
                    text = re.sub(r"\s+", " ", text).strip()
                    # Truncate if too long (keep first ~8000 chars for LLM context)
                    return text[:8000]
                else:
                    return response.text[:8000]

        except httpx.HTTPError as e:
            raise InputError(f"Failed to fetch URL {url}: {e}")

    def read_file_content(self, file_path: str) -> str:
        """Read content from a local file.

        Args:
            file_path: Path to the file.

        Returns:
            File content as string.

        Raises:
            InputError: If the file cannot be read.
        """
        path = Path(file_path).expanduser()
        if not path.exists():
            raise InputError(f"File not found: {file_path}")

        try:
            content = path.read_text(encoding="utf-8")
            # Truncate if too long
            return content[:8000]
        except OSError as e:
            raise InputError(f"Cannot read file {file_path}: {e}")

    async def parse(self, topic: str) -> TopicKnowledge:
        """Parse a topic input into structured TopicKnowledge.

        Args:
            topic: Raw topic input (URL, file path, or text).

        Returns:
            Populated TopicKnowledge instance.

        Raises:
            InputError: If the input cannot be parsed.
            LLMError: If the LLM fails to extract knowledge.
        """
        input_type = self.detect_input_type(topic)
        source_url: Optional[str] = None

        if input_type == TopicInputType.URL:
            raw_content = await self.fetch_url_content(topic.strip())
            source_url = topic.strip()
        elif input_type == TopicInputType.FILE:
            raw_content = self.read_file_content(topic.strip())
        else:
            raw_content = topic.strip()

        # Use LLM to extract structured knowledge
        system_prompt = build_extraction_system_prompt()
        user_prompt = build_extraction_user_prompt(raw_content, input_type.value)

        try:
            response = await self.llm.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=2048,
                temperature=0.3,  # Lower temp for extraction accuracy
            )
        except Exception as e:
            raise LLMError(f"Failed to extract topic knowledge: {e}")

        # Parse the LLM's JSON response
        try:
            # Clean up the response - remove markdown fences if present
            cleaned = response.strip()
            if cleaned.startswith("```"):
                # Remove markdown code fences
                cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
                cleaned = re.sub(r"\n?```\s*$", "", cleaned)

            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise LLMError(
                f"LLM returned invalid JSON for topic extraction: {e}\n"
                f"Response was: {response[:500]}"
            )

        # Build TopicKnowledge model
        try:
            knowledge = TopicKnowledge(
                raw_input=topic,
                input_type=input_type,
                source_url=source_url,
                name=data.get("name", "Unknown Topic"),
                one_liner=data.get("one_liner", "")[:280],
                description=data.get("description", ""),
                key_facts=data.get("key_facts", ["No key facts extracted"]),
                features=data.get("features", []),
                value_propositions=data.get(
                    "value_propositions", ["Interesting topic"]
                ),
                target_audience=data.get("target_audience", ["Developers"]),
                tech_stack=data.get("tech_stack", []),
                category=data.get("category", "announcement"),
                extracted_at=datetime.now(timezone.utc),
                llm_provider=self.llm.provider_name,
                llm_model=self.llm.get_model_name(),
            )
            return knowledge
        except Exception as e:
            raise LLMError(f"Failed to construct TopicKnowledge: {e}")
