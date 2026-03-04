"""Lobsters adapter using Playwright browser automation."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from content_cannon.adapters.base import BrowserAdapter
from content_cannon.config.paths import get_browser_state_dir
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class Adapter(BrowserAdapter):
    """Lobsters browser adapter for link submissions."""

    platform_name = "lobsters"
    display_name = "Lobsters"

    def __init__(self) -> None:
        self._email: Optional[str] = None
        self._credentials: Optional[dict[str, Any]] = None
        self._state_path: Optional[Path] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Store Lobsters credentials reference for browser login.

        The password is kept in the credentials dict and retrieved only
        when needed for login, rather than stored as a plain string attribute.
        """
        self._email = credentials.get("email")
        self._credentials = credentials
        self._state_path = get_browser_state_dir() / "lobsters_state.json"

    def _get_password(self) -> Optional[str]:
        """Retrieve password from credentials only when needed."""
        if self._credentials is None:
            return None
        return self._credentials.get("password")

    async def validate_credentials(self) -> bool:
        """Verify Lobsters credentials by attempting login."""
        password = self._get_password()
        if not self._email or not password:
            return False

        try:
            context = await self._get_context(state_path=self._state_path)
            page = await context.new_page()

            await page.goto("https://lobste.rs")
            await page.wait_for_load_state("networkidle")

            # Check if logged in
            logout = await page.query_selector('a[href="/logout"]')
            if logout:
                await page.close()
                await self._cleanup()
                return True

            # Login
            await page.goto("https://lobste.rs/login")
            await page.fill('input[name="email"]', self._email)
            await page.fill('input[name="password"]', password)
            await page.click('input[type="submit"]')
            await page.wait_for_load_state("networkidle")

            logout = await page.query_selector('a[href="/logout"]')
            success = logout is not None

            if success and self._state_path:
                await self._save_encrypted_state(self._state_path)

            await page.close()
            await self._cleanup()
            return success

        except Exception:
            await self._cleanup()
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Submit a link to Lobsters via browser automation."""
        password = self._get_password()
        if not self._email or not password:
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
            await page.goto("https://lobste.rs")
            logout = await page.query_selector('a[href="/logout"]')

            if not logout:
                await page.goto("https://lobste.rs/login")
                await page.fill('input[name="email"]', self._email)
                await page.fill('input[name="password"]', password)
                await page.click('input[type="submit"]')
                await page.wait_for_load_state("networkidle")

            # Navigate to story submission
            await page.goto("https://lobste.rs/stories/new")
            await page.wait_for_load_state("networkidle")

            # Fill the form
            title = content.title or content.body[:100]
            await page.fill('input[name="story[title]"]', title)

            if content.canonical_url:
                await page.fill('input[name="story[url]"]', str(content.canonical_url))
            else:
                text_area = await page.query_selector('textarea[name="story[description]"]')
                if text_area:
                    await text_area.fill(content.body[:5000])

            # Select tags if available
            for tag in content.tags[:3]:
                tag_checkbox = await page.query_selector(f'input[value="{tag}"]')
                if tag_checkbox:
                    await tag_checkbox.check()

            # Submit
            submit = await page.query_selector('input[type="submit"][value="Submit"]')
            if submit:
                await submit.click()
                await page.wait_for_load_state("networkidle")

            post_url = page.url

            if self._state_path:
                await self._save_encrypted_state(self._state_path)

            await page.close()
            await self._cleanup()

            # Check if we're still on the new story page (error)
            if "stories/new" in post_url:
                return PublishResult(
                    platform_name=self.platform_name,
                    success=False,
                    error_message="Submission failed. Check Lobsters for error details.",
                    error_code="SUBMIT_FAILED",
                    retryable=True,
                )

            return PublishResult(
                platform_name=self.platform_name,
                success=True,
                post_url=post_url,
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
        title = content.title or content.body[:100]
        tags = ", ".join(content.tags[:3]) if content.tags else "none"

        lines = [f"[bold]Title:[/bold] {title}"]

        if content.canonical_url:
            lines.append(f"[bold]URL:[/bold]   {content.canonical_url}")
        else:
            lines.extend(["", content.body[:300]])

        lines.append(f"\n[dim]Tags: {tags}[/dim]")
        return "\n".join(lines)
