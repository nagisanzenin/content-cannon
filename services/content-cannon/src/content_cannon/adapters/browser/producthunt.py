"""Product Hunt adapter using Playwright browser automation."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from content_cannon.adapters.base import BrowserAdapter
from content_cannon.config.paths import get_browser_state_dir
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class Adapter(BrowserAdapter):
    """Product Hunt browser adapter for launch prep content."""

    platform_name = "producthunt"
    display_name = "Product Hunt"

    def __init__(self) -> None:
        self._email: Optional[str] = None
        self._credentials: Optional[dict[str, Any]] = None
        self._state_path: Optional[Path] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Store Product Hunt credentials reference for browser login.

        The password is kept in the credentials dict and retrieved only
        when needed for login, rather than stored as a plain string attribute.
        """
        self._email = credentials.get("email")
        self._credentials = credentials
        self._state_path = get_browser_state_dir() / "producthunt_state.json"

    def _get_password(self) -> Optional[str]:
        """Retrieve password from credentials only when needed."""
        if self._credentials is None:
            return None
        return self._credentials.get("password")

    async def validate_credentials(self) -> bool:
        """Verify PH credentials by attempting login."""
        password = self._get_password()
        if not self._email or not password:
            return False

        try:
            context = await self._get_context(state_path=self._state_path)
            page = await context.new_page()

            await page.goto("https://www.producthunt.com")
            await page.wait_for_load_state("networkidle")

            # Check if already logged in (look for user avatar or profile link)
            profile_link = await page.query_selector('[data-test="user-menu"]')
            if profile_link:
                await page.close()
                return True

            # Try login
            await page.goto("https://www.producthunt.com/login")
            await page.wait_for_load_state("networkidle")

            email_input = await page.query_selector('input[name="email"], input[type="email"]')
            if email_input:
                await email_input.fill(self._email)

            password_input = await page.query_selector('input[name="password"], input[type="password"]')
            if password_input:
                await password_input.fill(password)

            submit_btn = await page.query_selector('button[type="submit"]')
            if submit_btn:
                await submit_btn.click()
                await page.wait_for_load_state("networkidle")

            # Verify login actually succeeded by checking for user menu
            await page.goto("https://www.producthunt.com")
            await page.wait_for_load_state("networkidle")
            profile_link = await page.query_selector('[data-test="user-menu"]')
            success = profile_link is not None

            if success and self._state_path:
                await self._save_encrypted_state(self._state_path)

            await page.close()
            await self._cleanup()
            return success

        except Exception:
            await self._cleanup()
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Submit content to Product Hunt via browser."""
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

            # Navigate to Product Hunt and login if needed
            await page.goto("https://www.producthunt.com/posts/new")
            await page.wait_for_load_state("networkidle")

            # Check if redirected to login
            if "login" in page.url:
                email_input = await page.query_selector('input[name="email"], input[type="email"]')
                if email_input:
                    await email_input.fill(self._email)
                password_input = await page.query_selector('input[name="password"], input[type="password"]')
                if password_input:
                    await password_input.fill(password)
                submit_btn = await page.query_selector('button[type="submit"]')
                if submit_btn:
                    await submit_btn.click()
                    await page.wait_for_load_state("networkidle")

                await page.goto("https://www.producthunt.com/posts/new")
                await page.wait_for_load_state("networkidle")

            # Fill in the post form
            # Product Hunt's form is dynamic, so we try multiple selectors
            title = content.title or content.body[:60]

            # Try to fill name/title
            name_input = await page.query_selector(
                'input[name="name"], input[placeholder*="name"], input[aria-label*="Name"]'
            )
            if name_input:
                await name_input.fill(title)

            # Try to fill tagline
            tagline_input = await page.query_selector(
                'input[name="tagline"], input[placeholder*="tagline"], textarea[name="tagline"]'
            )
            if tagline_input:
                tagline = content.body[:60] if content.body else title
                await tagline_input.fill(tagline)

            # Try to fill URL
            if content.canonical_url:
                url_input = await page.query_selector(
                    'input[name="url"], input[type="url"], input[placeholder*="URL"]'
                )
                if url_input:
                    await url_input.fill(str(content.canonical_url))

            # Try to fill description
            desc_area = await page.query_selector(
                'textarea[name="description"], textarea[placeholder*="description"]'
            )
            if desc_area:
                await desc_area.fill(content.body[:500])

            # Try to submit
            submit_btn = await page.query_selector(
                'button[type="submit"], button:has-text("Submit"), button:has-text("Launch")'
            )
            if submit_btn:
                await submit_btn.click()
                await page.wait_for_load_state("networkidle")

            post_url = page.url

            if self._state_path:
                await self._save_encrypted_state(self._state_path)

            await page.close()
            await self._cleanup()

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
        title = content.title or "Untitled"
        tagline = content.body[:60] if content.body else ""

        lines = [
            f"[bold]Name:[/bold]    {title}",
            f"[bold]Tagline:[/bold] {tagline}",
        ]

        if content.canonical_url:
            lines.append(f"[bold]URL:[/bold]     {content.canonical_url}")

        if content.body:
            lines.extend(["", content.body[:300]])
            if len(content.body) > 300:
                lines.append("...")

        return "\n".join(lines)
