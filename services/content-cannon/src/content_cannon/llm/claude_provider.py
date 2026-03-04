"""Claude API LLM provider using Anthropic SDK."""

import os
from typing import Optional

from content_cannon.exceptions import LLMError
from content_cannon.llm.base import LLMProvider


class ClaudeProvider(LLMProvider):
    """LLM provider using Anthropic's Claude API."""

    provider_name = "claude"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514",
    ) -> None:
        self.api_key = api_key or os.environ.get("CC_ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
        self.model = model
        self._client = None

    def _get_client(self):  # type: ignore[no-untyped-def]
        """Lazily initialize the Anthropic client."""
        if self._client is None:
            if not self.api_key:
                raise LLMError(
                    "Anthropic API key not configured. "
                    "Set CC_ANTHROPIC_API_KEY environment variable or configure in config.yaml.",
                    provider="claude",
                )
            try:
                import anthropic
                self._client = anthropic.AsyncAnthropic(api_key=self.api_key)
            except ImportError:
                raise LLMError(
                    "anthropic package not installed. Run: pip install anthropic",
                    provider="claude",
                )
        return self._client

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """Generate text using Claude API.

        Args:
            system_prompt: System-level instructions.
            user_prompt: User message / prompt.
            max_tokens: Maximum tokens in response.
            temperature: Sampling temperature.

        Returns:
            Generated text string.
        """
        client = self._get_client()

        try:
            response = await client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt},
                ],
            )

            # Extract text from response
            text_parts = []
            for block in response.content:
                if hasattr(block, "text"):
                    text_parts.append(block.text)

            if not text_parts:
                raise LLMError(
                    "Claude returned empty response",
                    provider="claude",
                )

            return "\n".join(text_parts)

        except LLMError:
            raise
        except Exception as e:
            raise LLMError(
                f"Claude API error: {e}",
                provider="claude",
            ) from e

    async def is_available(self) -> bool:
        """Check if Claude API is reachable."""
        if not self.api_key:
            return False

        try:
            client = self._get_client()
            # Send a minimal request to check connectivity
            response = await client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception:
            return False

    def get_model_name(self) -> str:
        """Return the Claude model being used."""
        return self.model
