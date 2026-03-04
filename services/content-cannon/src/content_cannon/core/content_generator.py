"""Content generation orchestrator — uses LLM + culture profiles + templates."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import yaml

from content_cannon.config.paths import get_culture_profiles_dir, get_templates_dir
from content_cannon.exceptions import LLMError
from content_cannon.llm.base import LLMProvider
from content_cannon.llm.prompts import (
    build_generation_system_prompt,
    build_generation_user_prompt,
)
from content_cannon.models.content import GeneratedContent, ThreadTweet
from content_cannon.models.culture import CultureProfile
from content_cannon.models.platform_config import PlatformConfig
from content_cannon.models.topic import TopicKnowledge


class ContentGenerator:
    """Generates platform-specific content using LLM and culture profiles."""

    def __init__(self, llm_provider: LLMProvider) -> None:
        self.llm = llm_provider
        self._culture_cache: dict[str, CultureProfile] = {}

    def load_culture_profile(self, platform_name: str) -> CultureProfile:
        """Load a platform's culture profile from YAML.

        Args:
            platform_name: The platform identifier.

        Returns:
            Loaded CultureProfile instance.
        """
        if platform_name in self._culture_cache:
            return self._culture_cache[platform_name]

        profiles_dir = get_culture_profiles_dir()
        profile_path = profiles_dir / f"{platform_name}.yaml"

        if not profile_path.exists():
            # Return a minimal default profile
            profile = CultureProfile(
                platform_name=platform_name,
                display_name=platform_name.title(),
                audience_description=f"Users of {platform_name}",
                audience_expertise="mixed",
                tone="professional",
                voice_guidelines=["Be clear and concise", "Add value to the reader"],
                format_type="markdown",
                title_guidelines=["Be descriptive", "Avoid clickbait"],
                body_guidelines=["Be informative", "Share genuine insights"],
                max_length=5000,
                good_examples=[
                    {
                        "title": "Example Post",
                        "excerpt": "An informative post about a technical topic...",
                        "why_it_works": "Clear, useful, and not promotional",
                    }
                ],
                anti_patterns=[
                    {
                        "pattern": "Overly promotional content",
                        "example": "BUY NOW! Best product ever!",
                        "consequence": "Gets flagged or downvoted",
                    }
                ],
                self_promotion_rules=["Share genuine value, not just self-promotion"],
            )
            self._culture_cache[platform_name] = profile
            return profile

        try:
            with open(profile_path, "r") as f:
                data = yaml.safe_load(f)
            profile = CultureProfile.model_validate(data)
            self._culture_cache[platform_name] = profile
            return profile
        except Exception as e:
            # Return minimal default on error
            profile = CultureProfile(
                platform_name=platform_name,
                display_name=platform_name.title(),
                audience_description=f"Users of {platform_name}",
                audience_expertise="mixed",
                tone="professional",
                voice_guidelines=["Be clear and concise"],
                format_type="markdown",
                title_guidelines=["Be descriptive"],
                body_guidelines=["Be informative"],
                max_length=5000,
                good_examples=[
                    {
                        "title": "Example Post",
                        "excerpt": "Informative content...",
                        "why_it_works": "Clear and useful",
                    }
                ],
                anti_patterns=[
                    {
                        "pattern": "Spam",
                        "example": "Buy now!",
                        "consequence": "Flagged",
                    }
                ],
                self_promotion_rules=["Be genuine"],
            )
            self._culture_cache[platform_name] = profile
            return profile

    async def generate_content(
        self,
        topic: TopicKnowledge,
        platform_name: str,
        platform_config: PlatformConfig,
        canonical_url: Optional[str] = None,
    ) -> GeneratedContent:
        """Generate content for a single platform.

        Args:
            topic: The extracted topic knowledge.
            platform_name: Target platform identifier.
            platform_config: Platform-specific configuration.
            canonical_url: Optional canonical URL.

        Returns:
            Generated content ready for publishing.

        Raises:
            LLMError: If content generation fails.
        """
        culture_profile = self.load_culture_profile(platform_name)

        system_prompt = build_generation_system_prompt(culture_profile)

        # Apply tone override if configured
        if platform_config.tone_override:
            system_prompt += f"\n\nTONE OVERRIDE: {platform_config.tone_override}"

        user_prompt = build_generation_user_prompt(
            topic=topic,
            platform_name=platform_name,
            canonical_url=canonical_url,
        )

        try:
            response = await self.llm.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=platform_config.max_length or culture_profile.max_length,
                temperature=0.7,
            )
        except Exception as e:
            raise LLMError(f"Content generation failed for {platform_name}: {e}")

        # Parse LLM response
        try:
            cleaned = response.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
                cleaned = re.sub(r"\n?```\s*$", "", cleaned)
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # If not valid JSON, treat the entire response as body text
            data = {"title": topic.name, "body": response.strip(), "tags": []}

        title = data.get("title")
        body = data.get("body", response.strip())
        tags = data.get("tags", [])

        # Handle Twitter thread generation
        thread = None
        if platform_name == "twitter" and len(body) > 280:
            thread = self._split_into_thread(body)
            body = thread[0].text if thread else body

        # Build the GeneratedContent
        content = GeneratedContent(
            platform_name=platform_name,
            title=title,
            body=body,
            tags=tags,
            canonical_url=canonical_url,
            thread=thread,
            format_type=culture_profile.format_type,
            generated_at=datetime.now(timezone.utc),
            llm_provider=self.llm.provider_name,
            llm_model=self.llm.get_model_name(),
        )

        # Apply platform-specific metadata
        if platform_name == "reddit":
            settings = platform_config.settings
            if isinstance(settings, dict):
                content.post_type = settings.get("post_type", "text")
                subreddits = settings.get("subreddits", ["programming"])
                if subreddits:
                    content.subreddit = subreddits[0]
            else:
                content.post_type = getattr(settings, "post_type", "text")
                subreddits = getattr(settings, "subreddits", ["programming"])
                if subreddits:
                    content.subreddit = subreddits[0]

        return content

    def _split_into_thread(self, text: str, max_len: int = 280) -> list[ThreadTweet]:
        """Split text into a Twitter thread.

        Args:
            text: The text to split.
            max_len: Maximum characters per tweet.

        Returns:
            List of ThreadTweet objects.
        """
        # Split on paragraph boundaries first
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        tweets: list[ThreadTweet] = []
        current_text = ""
        position = 1

        for para in paragraphs:
            if len(current_text) + len(para) + 2 <= max_len:
                if current_text:
                    current_text += "\n\n" + para
                else:
                    current_text = para
            else:
                if current_text:
                    tweets.append(ThreadTweet(text=current_text[:max_len], position=position))
                    position += 1
                # If the paragraph itself is too long, split by sentences
                if len(para) > max_len:
                    sentences = re.split(r"(?<=[.!?])\s+", para)
                    current_text = ""
                    for sentence in sentences:
                        if len(current_text) + len(sentence) + 1 <= max_len:
                            current_text = (current_text + " " + sentence).strip()
                        else:
                            if current_text:
                                tweets.append(
                                    ThreadTweet(text=current_text[:max_len], position=position)
                                )
                                position += 1
                            current_text = sentence[:max_len]
                else:
                    current_text = para

        if current_text:
            tweets.append(ThreadTweet(text=current_text[:max_len], position=position))

        return tweets

    async def generate_all(
        self,
        topic: TopicKnowledge,
        platforms: dict[str, PlatformConfig],
        canonical_url: Optional[str] = None,
    ) -> dict[str, GeneratedContent]:
        """Generate content for all specified platforms.

        Args:
            topic: The extracted topic knowledge.
            platforms: Dict of platform_name -> PlatformConfig.
            canonical_url: Optional canonical URL.

        Returns:
            Dict of platform_name -> GeneratedContent.
        """
        contents: dict[str, GeneratedContent] = {}

        for platform_name, config in platforms.items():
            if not config.enabled:
                continue
            try:
                content = await self.generate_content(
                    topic=topic,
                    platform_name=platform_name,
                    platform_config=config,
                    canonical_url=canonical_url,
                )
                contents[platform_name] = content
            except LLMError as e:
                # Log error but continue with other platforms
                contents[platform_name] = GeneratedContent(
                    platform_name=platform_name,
                    body=f"[Generation failed: {e}]",
                    llm_provider=self.llm.provider_name,
                    llm_model=self.llm.get_model_name(),
                )

        return contents
