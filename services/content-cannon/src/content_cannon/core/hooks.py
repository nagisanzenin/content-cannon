"""Pre-publish and post-publish hook system."""

import asyncio
from typing import Any, Callable, Coroutine, Optional

from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


# Hook type aliases
PrePublishHook = Callable[[str, GeneratedContent], Coroutine[Any, Any, Optional[GeneratedContent]]]
PostPublishHook = Callable[[str, PublishResult], Coroutine[Any, Any, None]]


class HookRunner:
    """Manages and executes pre-publish and post-publish hooks."""

    def __init__(self) -> None:
        self._pre_hooks: list[PrePublishHook] = []
        self._post_hooks: list[PostPublishHook] = []

    def register_pre_hook(self, hook: PrePublishHook) -> None:
        """Register a pre-publish hook.

        Pre-hooks receive (platform_name, content) and can modify the content.
        Returning None means no modification.

        Args:
            hook: Async callable taking (platform_name, GeneratedContent).
        """
        self._pre_hooks.append(hook)

    def register_post_hook(self, hook: PostPublishHook) -> None:
        """Register a post-publish hook.

        Post-hooks receive (platform_name, result) for logging/notification.

        Args:
            hook: Async callable taking (platform_name, PublishResult).
        """
        self._post_hooks.append(hook)

    async def run_pre_hooks(
        self, platform_name: str, content: GeneratedContent
    ) -> GeneratedContent:
        """Run all pre-publish hooks in sequence.

        Args:
            platform_name: The target platform.
            content: The content to potentially modify.

        Returns:
            The (possibly modified) content.
        """
        current = content
        for hook in self._pre_hooks:
            try:
                result = await hook(platform_name, current)
                if result is not None:
                    current = result
            except Exception:
                # Hooks should not block publishing
                pass
        return current

    async def run_post_hooks(
        self, platform_name: str, result: PublishResult
    ) -> None:
        """Run all post-publish hooks in parallel.

        Args:
            platform_name: The platform that was published to.
            result: The publish result.
        """
        if not self._post_hooks:
            return

        tasks = [hook(platform_name, result) for hook in self._post_hooks]
        await asyncio.gather(*tasks, return_exceptions=True)

    def clear(self) -> None:
        """Remove all registered hooks."""
        self._pre_hooks.clear()
        self._post_hooks.clear()
