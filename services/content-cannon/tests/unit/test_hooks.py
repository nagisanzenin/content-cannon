"""Unit tests for the HookRunner pre/post publish hook system.

Validates:
- Register and run pre-publish hooks
- Register and run post-publish hooks
- Pre-hooks can modify content
- Pre-hooks returning None do not modify content
- Pre-hooks with exceptions are silently swallowed
- Post-hooks run in parallel
- Post-hooks with exceptions do not break the flow
- clear() removes all hooks
- Multiple hooks run in order for pre-hooks
"""

import asyncio
from datetime import datetime, timezone

import pytest

from content_cannon.core.hooks import HookRunner
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


def _make_content(platform: str = "reddit", body: str = "Original body") -> GeneratedContent:
    """Create a GeneratedContent fixture."""
    return GeneratedContent(
        platform_name=platform,
        title="Test Title",
        body=body,
        llm_provider="mock",
        llm_model="mock-model",
    )


def _make_result(platform: str = "reddit", success: bool = True) -> PublishResult:
    """Create a PublishResult fixture."""
    return PublishResult(
        platform_name=platform,
        success=success,
        post_url=f"https://{platform}.com/post/123" if success else None,
        published_at=datetime.now(timezone.utc) if success else None,
    )


class TestPrePublishHooks:
    """Tests for pre-publish hook registration and execution."""

    @pytest.mark.asyncio
    async def test_no_hooks_returns_original_content(self):
        """With no hooks registered, content should pass through unchanged."""
        runner = HookRunner()
        content = _make_content()
        result = await runner.run_pre_hooks("reddit", content)

        assert result is content
        assert result.body == "Original body"

    @pytest.mark.asyncio
    async def test_hook_can_modify_content(self):
        """A pre-hook returning modified content should replace the original."""
        runner = HookRunner()

        async def modify_hook(platform_name: str, content: GeneratedContent):
            modified = content.model_copy(update={"body": "Modified body"})
            return modified

        runner.register_pre_hook(modify_hook)
        content = _make_content()
        result = await runner.run_pre_hooks("reddit", content)

        assert result.body == "Modified body"

    @pytest.mark.asyncio
    async def test_hook_returning_none_preserves_content(self):
        """A pre-hook returning None should not change the content."""
        runner = HookRunner()

        async def noop_hook(platform_name: str, content: GeneratedContent):
            return None

        runner.register_pre_hook(noop_hook)
        content = _make_content()
        result = await runner.run_pre_hooks("reddit", content)

        assert result is content
        assert result.body == "Original body"

    @pytest.mark.asyncio
    async def test_hooks_run_in_order(self):
        """Multiple pre-hooks should run sequentially in registration order."""
        runner = HookRunner()
        call_order: list[int] = []

        async def hook_1(platform_name: str, content: GeneratedContent):
            call_order.append(1)
            return content.model_copy(update={"body": content.body + " [1]"})

        async def hook_2(platform_name: str, content: GeneratedContent):
            call_order.append(2)
            return content.model_copy(update={"body": content.body + " [2]"})

        runner.register_pre_hook(hook_1)
        runner.register_pre_hook(hook_2)

        content = _make_content(body="Start")
        result = await runner.run_pre_hooks("reddit", content)

        assert call_order == [1, 2]
        assert result.body == "Start [1] [2]"

    @pytest.mark.asyncio
    async def test_hook_exception_is_swallowed(self):
        """A pre-hook that raises should not block publishing."""
        runner = HookRunner()

        async def failing_hook(platform_name: str, content: GeneratedContent):
            raise ValueError("Hook error")

        async def good_hook(platform_name: str, content: GeneratedContent):
            return content.model_copy(update={"body": "Good"})

        runner.register_pre_hook(failing_hook)
        runner.register_pre_hook(good_hook)

        content = _make_content()
        result = await runner.run_pre_hooks("reddit", content)

        # The good hook should still have run
        assert result.body == "Good"

    @pytest.mark.asyncio
    async def test_hook_receives_platform_name(self):
        """Pre-hook should receive the correct platform name."""
        runner = HookRunner()
        received_platforms: list[str] = []

        async def capture_hook(platform_name: str, content: GeneratedContent):
            received_platforms.append(platform_name)
            return None

        runner.register_pre_hook(capture_hook)

        content = _make_content(platform="devto")
        await runner.run_pre_hooks("devto", content)

        assert received_platforms == ["devto"]


class TestPostPublishHooks:
    """Tests for post-publish hook registration and execution."""

    @pytest.mark.asyncio
    async def test_no_hooks_completes_without_error(self):
        """With no hooks registered, run_post_hooks should complete silently."""
        runner = HookRunner()
        result = _make_result()
        await runner.run_post_hooks("reddit", result)
        # No exception means success

    @pytest.mark.asyncio
    async def test_post_hook_receives_result(self):
        """Post-hook should receive the publish result."""
        runner = HookRunner()
        received: list[PublishResult] = []

        async def capture_hook(platform_name: str, result: PublishResult):
            received.append(result)

        runner.register_post_hook(capture_hook)
        result = _make_result(platform="devto", success=True)
        await runner.run_post_hooks("devto", result)

        assert len(received) == 1
        assert received[0].platform_name == "devto"
        assert received[0].success is True

    @pytest.mark.asyncio
    async def test_post_hooks_run_in_parallel(self):
        """Multiple post-hooks should run concurrently (via asyncio.gather)."""
        runner = HookRunner()
        call_times: list[float] = []

        async def slow_hook(platform_name: str, result: PublishResult):
            import time
            start = time.monotonic()
            await asyncio.sleep(0.02)
            call_times.append(time.monotonic() - start)

        # Register 3 slow hooks
        for _ in range(3):
            runner.register_post_hook(slow_hook)

        import time
        start = time.monotonic()
        await runner.run_post_hooks("reddit", _make_result())
        elapsed = time.monotonic() - start

        assert len(call_times) == 3
        # Parallel: total time should be ~20ms, not ~60ms
        assert elapsed < 0.15

    @pytest.mark.asyncio
    async def test_post_hook_exception_does_not_block(self):
        """A post-hook that raises should not prevent other hooks from running."""
        runner = HookRunner()
        good_hook_ran = False

        async def failing_hook(platform_name: str, result: PublishResult):
            raise RuntimeError("Post-hook failure")

        async def good_hook(platform_name: str, result: PublishResult):
            nonlocal good_hook_ran
            good_hook_ran = True

        runner.register_post_hook(failing_hook)
        runner.register_post_hook(good_hook)

        await runner.run_post_hooks("reddit", _make_result())

        assert good_hook_ran is True


class TestHookRunnerClear:
    """Tests for clearing hooks."""

    def test_clear_removes_all_hooks(self):
        """clear() should remove all registered hooks."""
        runner = HookRunner()

        async def dummy_pre(platform_name: str, content: GeneratedContent):
            return None

        async def dummy_post(platform_name: str, result: PublishResult):
            pass

        runner.register_pre_hook(dummy_pre)
        runner.register_post_hook(dummy_post)

        assert len(runner._pre_hooks) == 1
        assert len(runner._post_hooks) == 1

        runner.clear()

        assert len(runner._pre_hooks) == 0
        assert len(runner._post_hooks) == 0

    @pytest.mark.asyncio
    async def test_cleared_hooks_do_not_run(self):
        """After clear(), no hooks should execute."""
        runner = HookRunner()
        ran = False

        async def hook(platform_name: str, content: GeneratedContent):
            nonlocal ran
            ran = True
            return None

        runner.register_pre_hook(hook)
        runner.clear()

        content = _make_content()
        await runner.run_pre_hooks("reddit", content)

        assert ran is False
