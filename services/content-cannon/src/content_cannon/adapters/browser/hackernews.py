"""Hacker News adapter using Playwright browser automation."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from content_cannon.adapters.base import BrowserAdapter
from content_cannon.config.paths import get_browser_state_dir
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class Adapter(BrowserAdapter):
    """Hacker News browser adapter for Show HN / link submissions."""

    platform_name = "hn"
    display_name = "Hacker News"

    def __init__(self) -> None:
        self._username: Optional[str] = None
        self._credentials: Optional[dict[str, Any]] = None
        self._state_path: Optional[Path] = None
        self._authenticated: bool = False

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Store HN credentials reference for browser login.

        The password is kept in the credentials dict and retrieved only
        when needed for login, rather than stored as a plain string attribute.
        """
        self._username = credentials.get("username")
        self._credentials = credentials
        self._state_path = get_browser_state_dir() / "hn_state.json"

    def _get_password(self) -> Optional[str]:
        """Retrieve password from credentials only when needed."""
        if self._credentials is None:
            return None
        return self._credentials.get("password")

    async def validate_credentials(self) -> bool:
        """Verify HN credentials by attempting login."""
        password = self._get_password()
        if not self._username or not password:
            return False

        try:
            context = await self._get_context(state_path=self._state_path)
            page = await context.new_page()

            await page.goto("https://news.ycombinator.com/news")
            # Check if already logged in
            logout_link = await page.query_selector('a[href="logout"]')
            if logout_link:
                await page.close()
                return True

            # Try to log in
            await page.goto("https://news.ycombinator.com/login")
            await page.fill('input[name="acct"]', self._username)
            await page.fill('input[name="pw"]', password)
            await page.click('input[type="submit"]')
            await page.wait_for_load_state("networkidle")

            # Check if login succeeded
            logout_link = await page.query_selector('a[href*="logout"]')
            success = logout_link is not None

            if success and self._state_path:
                await self._save_encrypted_state(self._state_path)

            await page.close()
            return success

        except Exception:
            return False
        finally:
            await self._cleanup()

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Submit to Hacker News via browser automation."""
        password = self._get_password()
        if not self._username or not password:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated. Call authenticate() first.",
                error_code="AUTH_FAILED",
                retryable=False,
            )

        try:
            context = await self._get_context(state_path=self._state_path)
            page = await context.new_page()

            # Login if needed
            await page.goto("https://news.ycombinator.com/login")
            user_link = await page.query_selector(f'a[href="user?id={self._username}"]')

            if not user_link:
                await page.fill('input[name="acct"]', self._username)
                await page.fill('input[name="pw"]', password)
                await page.click('input[type="submit"]')
                await page.wait_for_load_state("networkidle")

            # Navigate to submit page
            await page.goto("https://news.ycombinator.com/submit")

            # Fill the submission form
            title = content.title or content.body[:80]
            await page.fill('input[name="title"]', title)

            if content.canonical_url:
                await page.fill('input[name="url"]', str(content.canonical_url))
            else:
                # Text post
                text_area = await page.query_selector('textarea[name="text"]')
                if text_area:
                    await text_area.fill(content.body[:2000])

            # Submit
            await page.click('input[type="submit"]')
            await page.wait_for_load_state("networkidle")

            # Try to get the post URL
            current_url = page.url

            # Check for errors
            if "submit" in current_url:
                # Likely still on submit page = error
                error_el = await page.query_selector(".error, .errormsg")
                error_text = "Submission may have failed. Check HN directly."
                if error_el:
                    error_text = await error_el.text_content() or error_text

                await page.close()
                await self._cleanup()
                return PublishResult(
                    platform_name=self.platform_name,
                    success=False,
                    error_message=error_text,
                    error_code="SUBMIT_FAILED",
                    retryable=True,
                )

            # Save state (encrypted)
            if self._state_path:
                await self._save_encrypted_state(self._state_path)

            # Extract item ID from URL
            post_url = current_url
            if "item?id=" in current_url:
                post_id = current_url.split("item?id=")[-1]
            else:
                post_id = ""
                # Try to find the newest item from the user
                post_url = f"https://news.ycombinator.com/newest"

            await page.close()
            await self._cleanup()

            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url=post_url,
                platform_post_id=post_id,
                published_at=datetime.now(timezone.utc),
            )

        except Exception as e:
            await self._cleanup()
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message=str(e),
                error_code="EXCEPTION",
                retryable=True,
            )

    def preview(self, content: GeneratedContent) -> str:
        """Return Rich-formatted preview string."""
        title = content.title or content.body[:80]
        lines = [f"[bold]Title:[/bold] {title}"]

        if content.canonical_url:
            lines.append(f"[bold]URL:[/bold]   {content.canonical_url}")
        else:
            lines.extend(["", content.body[:300]])
            if len(content.body) > 300:
                lines.append("...")

        return "\n".join(lines)
