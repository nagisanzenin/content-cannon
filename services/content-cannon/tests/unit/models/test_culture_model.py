"""Tests for CultureProfile model."""

import pytest
from pydantic import ValidationError

from content_cannon.models.culture import AntiPattern, CultureExample, CultureProfile


class TestCultureExample:
    def test_valid_example(self) -> None:
        example = CultureExample(
            title="Test Post",
            excerpt="This is a great post about...",
            why_it_works="Clear, concise, and helpful",
        )
        assert example.title == "Test Post"


class TestAntiPattern:
    def test_valid_anti_pattern(self) -> None:
        pattern = AntiPattern(
            pattern="Spam",
            example="Buy now!",
            consequence="Banned",
        )
        assert pattern.pattern == "Spam"


class TestCultureProfile:
    def test_valid_profile(self) -> None:
        profile = CultureProfile(
            platform_name="test",
            display_name="Test Platform",
            audience_description="Developers and testers",
            audience_expertise="mixed",
            tone="casual",
            voice_guidelines=["Be friendly"],
            format_type="markdown",
            title_guidelines=["Be clear"],
            body_guidelines=["Be concise"],
            max_length=5000,
            good_examples=[
                CultureExample(
                    title="Good Post",
                    excerpt="Content...",
                    why_it_works="Helpful",
                )
            ],
            anti_patterns=[
                AntiPattern(
                    pattern="Spam",
                    example="Buy!",
                    consequence="Ban",
                )
            ],
            self_promotion_rules=["Be genuine"],
        )
        assert profile.platform_name == "test"
        assert profile.max_length == 5000

    def test_empty_examples_rejected(self) -> None:
        with pytest.raises(ValidationError):
            CultureProfile(
                platform_name="test",
                display_name="Test",
                audience_description="Users",
                audience_expertise="mixed",
                tone="casual",
                voice_guidelines=["Be nice"],
                format_type="markdown",
                title_guidelines=["Title"],
                body_guidelines=["Body"],
                max_length=5000,
                good_examples=[],  # min_length=1
                anti_patterns=[
                    AntiPattern(
                        pattern="Spam",
                        example="Buy!",
                        consequence="Ban",
                    )
                ],
                self_promotion_rules=["Rule"],
            )
