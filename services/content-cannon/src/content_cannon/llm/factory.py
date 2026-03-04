"""LLM provider factory based on configuration."""

from content_cannon.exceptions import LLMError
from content_cannon.llm.base import LLMProvider
from content_cannon.llm.claude_provider import ClaudeProvider
from content_cannon.llm.ollama_provider import OllamaProvider
from content_cannon.models.config import LLMConfig


def create_provider(config: LLMConfig) -> LLMProvider:
    """Create an LLM provider instance based on configuration.

    Args:
        config: LLM configuration from AppConfig.

    Returns:
        Initialized LLMProvider instance.

    Raises:
        LLMError: If the provider is unknown.
    """
    if config.provider == "claude":
        return ClaudeProvider(model=config.model)
    elif config.provider == "ollama":
        return OllamaProvider(
            model=config.model,
            host=config.ollama_host,
        )
    else:
        raise LLMError(
            f"Unknown LLM provider: {config.provider}. "
            "Supported providers: claude, ollama",
        )
