"""Parallel publishing engine using asyncio.gather."""

import asyncio
import time
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult

if TYPE_CHECKING:
    from content_cannon.adapters.base import BaseAdapter


class Publisher:
    """Publishes content to multiple platforms in parallel."""

    def __init__(
        self,
        max_browser_concurrency: int = 2,
        parallel: bool = True,
    ) -> None:
        self.max_browser_concurrency = max_browser_concurrency
        self.parallel = parallel

    async def publish_one(
        self,
        adapter: "BaseAdapter",
        content: GeneratedContent,
        browser_semaphore: asyncio.Semaphore | None = None,
    ) -> PublishResult:
        """Publish content to a single platform.

        Handles errors gracefully, always returns a PublishResult.

        Args:
            adapter: The platform adapter.
            content: The generated content to publish.
            browser_semaphore: Optional semaphore for browser adapters.

        Returns:
            PublishResult with success/failure information.
        """
        start_time = time.monotonic()

        try:
            # Apply delay if configured
            delay = getattr(adapter, "delay_seconds", 0.0)
            if delay > 0:
                await asyncio.sleep(delay)

            # Use semaphore for browser adapters
            if browser_semaphore and adapter.platform_type == "browser":
                async with browser_semaphore:
                    result = await adapter.publish(content)
            else:
                result = await adapter.publish(content)

            # Ensure timing is set
            duration = time.monotonic() - start_time
            result.duration_seconds = duration
            if result.success and result.published_at is None:
                result.published_at = datetime.now(timezone.utc)

            return result

        except Exception as e:
            duration = time.monotonic() - start_time
            return PublishResult(
                platform_name=adapter.platform_name,
                success=False,
                error_message=str(e),
                error_code="EXCEPTION",
                retryable=True,
                duration_seconds=duration,
            )

    @staticmethod
    async def _close_adapters(adapters: list["BaseAdapter"]) -> None:
        """Close all adapters to release resources (httpx clients, browsers).

        Args:
            adapters: List of adapters to close.
        """
        for adapter in adapters:
            try:
                close_fn = getattr(adapter, "close", None)
                if close_fn is not None:
                    await close_fn()
            except Exception:
                pass

    async def publish_all(
        self,
        adapters: list["BaseAdapter"],
        contents: dict[str, GeneratedContent],
    ) -> list[PublishResult]:
        """Publish content to all platforms in parallel.

        After publishing, all adapters are closed to release resources
        (httpx connections, Playwright browser processes).

        Args:
            adapters: List of initialized adapters.
            contents: Dict of platform_name -> GeneratedContent.

        Returns:
            List of PublishResult objects.
        """
        browser_semaphore = asyncio.Semaphore(self.max_browser_concurrency)

        # Build list of (adapter, content) pairs
        tasks: list[tuple["BaseAdapter", GeneratedContent]] = []
        for adapter in adapters:
            content = contents.get(adapter.platform_name)
            if content:
                tasks.append((adapter, content))

        if not tasks:
            return []

        try:
            if self.parallel:
                # Parallel publishing
                coroutines = [
                    self.publish_one(adapter, content, browser_semaphore)
                    for adapter, content in tasks
                ]
                raw_results = await asyncio.gather(*coroutines, return_exceptions=True)

                results: list[PublishResult] = []
                for i, raw in enumerate(raw_results):
                    if isinstance(raw, PublishResult):
                        results.append(raw)
                    elif isinstance(raw, Exception):
                        adapter, _ = tasks[i]
                        results.append(
                            PublishResult(
                                platform_name=adapter.platform_name,
                                success=False,
                                error_message=str(raw),
                                error_code="EXCEPTION",
                                retryable=True,
                            )
                        )
                    else:
                        adapter, _ = tasks[i]
                        results.append(
                            PublishResult(
                                platform_name=adapter.platform_name,
                                success=False,
                                error_message="Unknown result type",
                                error_code="UNKNOWN",
                                retryable=False,
                            )
                        )

                return results
            else:
                # Sequential publishing
                results = []
                for adapter, content in tasks:
                    result = await self.publish_one(adapter, content)
                    results.append(result)
                return results
        finally:
            # Always close adapters to release resources
            await self._close_adapters([adapter for adapter, _ in tasks])
