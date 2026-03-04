"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Abstract LLM provider interface.

    All LLM providers must implement generate(), is_available(), and get_model_name().
    """

    provider_name: str

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """Generate text from the LLM.

        Args:
            system_prompt: System-level instructions.
            user_prompt: User message / prompt.
            max_tokens: Maximum tokens in response.
            temperature: Sampling temperature.

        Returns:
            Raw text response from the LLM.
        """
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider is reachable and configured.

        Returns:
            True if the provider can accept requests.
        """
        ...

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the model identifier being used.

        Returns:
            Model name string.
        """
        ...
