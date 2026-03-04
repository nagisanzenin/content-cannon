"""Custom exception hierarchy for Content Cannon."""


class ContentCannonError(Exception):
    """Base exception for all Content Cannon errors."""

    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


class ConfigError(ContentCannonError):
    """Configuration-related errors (missing config, invalid values)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=3)


class AuthError(ContentCannonError):
    """Authentication and credential errors."""

    def __init__(self, message: str, platform: str | None = None) -> None:
        self.platform = platform
        prefix = f"[{platform}] " if platform else ""
        super().__init__(f"{prefix}{message}", exit_code=3)


class PublishError(ContentCannonError):
    """Publishing errors (API failures, rate limits, timeouts)."""

    def __init__(
        self,
        message: str,
        platform: str | None = None,
        retryable: bool = False,
        error_code: str | None = None,
    ) -> None:
        self.platform = platform
        self.retryable = retryable
        self.error_code = error_code
        prefix = f"[{platform}] " if platform else ""
        super().__init__(f"{prefix}{message}", exit_code=2)


class LLMError(ContentCannonError):
    """LLM provider errors (unavailable, generation failed)."""

    def __init__(self, message: str, provider: str | None = None) -> None:
        self.provider = provider
        prefix = f"[{provider}] " if provider else ""
        super().__init__(f"{prefix}{message}", exit_code=5)


class AdapterError(ContentCannonError):
    """Adapter-specific errors (initialization, validation)."""

    def __init__(self, message: str, adapter: str | None = None) -> None:
        self.adapter = adapter
        prefix = f"[{adapter}] " if adapter else ""
        super().__init__(f"{prefix}{message}", exit_code=2)


class InputError(ContentCannonError):
    """Input validation errors (invalid topic, unknown platform)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=4)


class CampaignError(ContentCannonError):
    """Campaign management errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=1)


class EncryptionError(ContentCannonError):
    """Encryption/decryption errors for credential store."""

    def __init__(self, message: str) -> None:
        super().__init__(message, exit_code=3)
