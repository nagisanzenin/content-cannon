"""Ollama LLM provider for local model inference."""

from typing import Optional

from content_cannon.exceptions import LLMError
from content_cannon.llm.base import LLMProvider


class OllamaProvider(LLMProvider):
    """LLM provider using Ollama for local model inference."""

    provider_name = "ollama"

    def __init__(
        self,
        model: str = "llama3.1:8b",
        host: str = "http://localhost:11434",
    ) -> None:
        self.model = model
        self.host = host
        self._client = None

    def _get_client(self):  # type: ignore[no-untyped-def]
        """Lazily initialize the Ollama client."""
        if self._client is None:
            try:
                import ollama
                self._client = ollama.AsyncClient(host=self.host)
            except ImportError:
                raise LLMError(
                    "ollama package not installed. Run: pip install ollama",
                    provider="ollama",
                )
        return self._client

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """Generate text using Ollama local model.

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
            response = await client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                options={
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            )

            content = response.get("message", {}).get("content", "")
            if not content:
                raise LLMError(
                    "Ollama returned empty response",
                    provider="ollama",
                )

            return content

        except LLMError:
            raise
        except Exception as e:
            raise LLMError(
                f"Ollama error: {e}",
                provider="ollama",
            ) from e

    async def is_available(self) -> bool:
        """Check if Ollama server is reachable."""
        try:
            client = self._get_client()
            # List models to check connectivity
            await client.list()
            return True
        except Exception:
            return False

    def get_model_name(self) -> str:
        """Return the Ollama model being used."""
        return self.model
