"""Reddit adapter using PRAW."""

import asyncio
from datetime import datetime, timezone
from typing import Any, Optional

from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class Adapter(APIAdapter):
    """Reddit adapter using PRAW for subreddit submissions."""

    platform_name = "reddit"
    display_name = "Reddit"

    def __init__(self) -> None:
        self._reddit: Any = None
        self._username: Optional[str] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Authenticate with Reddit using PRAW.

        Wraps the synchronous PRAW initialization in asyncio.to_thread.
        """
        def _init_praw() -> Any:
            import praw
            reddit = praw.Reddit(
                client_id=credentials["client_id"],
                client_secret=credentials["client_secret"],
                username=credentials["username"],
                password=credentials["password"],
                user_agent=f"content-cannon:v0.1.0 (by /u/{credentials['username']})",
            )
            return reddit

        self._reddit = await asyncio.to_thread(_init_praw)
        self._username = credentials.get("username")

    async def validate_credentials(self) -> bool:
        """Verify Reddit credentials are valid."""
        if not self._reddit:
            return False

        try:
            def _check() -> bool:
                me = self._reddit.user.me()
                return me is not None

            return await asyncio.to_thread(_check)
        except Exception:
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish to Reddit via PRAW subreddit.submit().

        Handles both text and link posts.
        """
        if not self._reddit:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated. Call authenticate() first.",
                error_code="AUTH_FAILED",
                retryable=False,
            )

        subreddit_name = content.subreddit or "programming"
        post_type = content.post_type or "text"

        try:
            def _submit() -> dict[str, str]:
                subreddit = self._reddit.subreddit(subreddit_name)

                if post_type == "link" and content.canonical_url:
                    submission = subreddit.submit(
                        title=content.title or content.body[:300],
                        url=str(content.canonical_url),
                    )
                else:
                    submission = subreddit.submit(
                        title=content.title or content.body[:300],
                        selftext=content.body,
                    )

                return {
                    "url": f"https://reddit.com{submission.permalink}",
                    "id": submission.id,
                }

            result = await asyncio.to_thread(_submit)

            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url=result["url"],
                platform_post_id=result["id"],
                published_at=datetime.now(timezone.utc),
                metadata={"subreddit": subreddit_name, "post_type": post_type},
            )

        except Exception as e:
            error_str = str(e)
            retryable = "429" in error_str or "rate" in error_str.lower()
            error_code = "RATE_LIMIT" if retryable else "PUBLISH_FAILED"

            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message=error_str,
                error_code=error_code,
                retryable=retryable,
            )

    def preview(self, content: GeneratedContent) -> str:
        """Return Rich-formatted preview string."""
        subreddit = content.subreddit or "programming"
        post_type = content.post_type or "text"
        title = content.title or content.body[:100]

        lines = [
            f"[bold]Title:[/bold] {title}",
            "",
        ]

        if post_type == "link" and content.canonical_url:
            lines.append(f"[bold]URL:[/bold] {content.canonical_url}")
        else:
            lines.append(content.body[:500])
            if len(content.body) > 500:
                lines.append("...")

        lines.extend([
            "",
            f"[dim]Type: {post_type} | Subreddit: r/{subreddit}[/dim]",
        ])

        return "\n".join(lines)
