"""IndieHackers adapter using Playwright browser automation."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from content_cannon.adapters.base import BrowserAdapter
from content_cannon.config.paths import get_browser_state_dir
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


class Adapter(BrowserAdapter):
    """IndieHackers browser adapter for community posts."""

    platform_name = "indiehackers"
    display_name = "IndieHackers"

    def __init__(self) -> None:
        self._email: Optional[str] = None
        self._credentials: Optional[dict[str, Any]] = None
        self._state_path: Optional[Path] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Store IndieHackers credentials reference for browser login.

        The password is kept in the credentials dict and retrieved only
        when needed for login, rather than stored as a plain string attribute.
        """
        self._email = credentials.get("email")
        self._credentials = credentials
        self._state_path = get_browser_state_dir() / "indiehackers_state.json"

    def _get_password(self) -> Optional[str]:
        """Retrieve password from credentials only when needed."""
        if self._credentials is None:
            return None
        return self._credentials.get("password")

    async def validate_credentials(self) -> bool:
        """Verify IndieHackers credentials by attempting login."""
        password = self._get_password()
        if not self._email or not password:
            return False

        try:
            context = await self._get_context(state_path=self._state_path)
            page = await context.new_page()

            await page.goto("https://www.indiehackers.com")
            await page.wait_for_load_state("networkidle")

            # Check if logged in (user avatar or profile link)
            avatar = await page.query_selector('.user-link, [data-test="avatar"]')
            if avatar:
                await page.close()
                await self._cleanup()
                return True

            # Try to log in
            await page.goto("https://www.indiehackers.com/sign-in")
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

            if self._state_path:
                await self._save_encrypted_state(self._state_path)

            await page.close()
            await self._cleanup()
            return True

        except Exception:
            await self._cleanup()
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Post to IndieHackers via browser automation."""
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

            # Navigate to post creation
            await page.goto("https://www.indiehackers.com")
            await page.wait_for_load_state("networkidle")

            # Check if logged in, login if needed
            avatar = await page.query_selector('.user-link, [data-test="avatar"]')
            if not avatar:
                await page.goto("https://www.indiehackers.com/sign-in")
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

            # Navigate to new post page
            await page.goto("https://www.indiehackers.com/new-post")
            await page.wait_for_load_state("networkidle")

            # Fill title
            title = content.title or content.body[:100]
            title_input = await page.query_selector(
                'input[name="title"], input[placeholder*="Title"], '
                '[contenteditable][data-placeholder*="Title"]'
            )
            if title_input:
                await title_input.fill(title)

            # Fill body
            body_area = await page.query_selector(
                'textarea[name="body"], [contenteditable][data-placeholder*="body"], '
                '.ProseMirror, .ql-editor'
            )
            if body_area:
                tag_name = await body_area.evaluate("el => el.tagName")
                if tag_name == "TEXTAREA":
                    await body_area.fill(content.body)
                else:
                    await body_area.click()
                    await page.keyboard.type(content.body[:3000])

            # Submit
            submit_btn = await page.query_selector(
                'button[type="submit"], button:has-text("Post"), button:has-text("Publish")'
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
        group = content.metadata.get("group", "general")

        lines = [
            f"[bold]Title:[/bold] {title}",
            f"[dim]Group: {group}[/dim]",
            "",
            content.body[:400],
        ]
        if len(content.body) > 400:
            lines.append("...")

        return "\n".join(lines)
