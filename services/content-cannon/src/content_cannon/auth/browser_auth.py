"""Playwright-based browser authentication for key extraction and session login."""

import asyncio
import os
from pathlib import Path
from typing import Optional

from content_cannon.constants import DEFAULT_BROWSER_STATE_DIR
from content_cannon.exceptions import AuthError


PLATFORM_LOGIN_URLS: dict[str, str] = {
    "hn": "https://news.ycombinator.com/login",
    "producthunt": "https://www.producthunt.com/login",
    "lobsters": "https://lobste.rs/login",
    "indiehackers": "https://www.indiehackers.com/sign-in",
}

PLATFORM_KEY_URLS: dict[str, str] = {
    "devto": "https://dev.to/settings/extensions",
    "hashnode": "https://hashnode.com/settings/developer",
    "medium": "https://medium.com/me/settings",
}


class BrowserAuthenticator:
    """Handles browser-based authentication for platforms without APIs."""

    def __init__(
        self,
        state_dir: Path | None = None,
        headed: bool = True,
    ) -> None:
        self.state_dir = state_dir or DEFAULT_BROWSER_STATE_DIR
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.headed = headed

    def _get_state_path(self, platform: str) -> Path:
        """Get the browser state file path for a platform."""
        return self.state_dir / f"{platform}_state.json"

    async def login_and_capture_session(
        self,
        platform: str,
        timeout: float = 120.0,
    ) -> dict[str, str]:
        """Open browser to login page, wait for user to log in, capture session cookies.

        Args:
            platform: Platform name (hn, producthunt, lobsters, indiehackers).
            timeout: Max seconds to wait for login.

        Returns:
            Dict of captured cookies.
        """
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise AuthError(
                "Playwright not installed. Run: pip install playwright && playwright install chromium",
                platform=platform,
            )

        login_url = PLATFORM_LOGIN_URLS.get(platform)
        if not login_url:
            raise AuthError(f"No login URL configured for {platform}", platform=platform)

        state_path = self._get_state_path(platform)

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=not self.headed)
            context = await browser.new_context()
            page = await context.new_page()

            await page.goto(login_url)

            # Wait for the user to manually log in
            # We detect success by checking for navigation away from login page
            # or by checking for session cookies
            elapsed = 0.0
            poll_interval = 1.0
            logged_in = False

            while elapsed < timeout:
                cookies = await context.cookies()
                # Check for common session cookie names
                session_cookies = [
                    c for c in cookies
                    if c["name"].lower() in (
                        "user", "session", "_session", "connect.sid",
                        "user_session", "token", "auth", "logged_in",
                    )
                    or "session" in c["name"].lower()
                    or "auth" in c["name"].lower()
                    or "token" in c["name"].lower()
                ]

                # Also check if we've navigated away from the login page
                current_url = page.url
                if current_url != login_url and session_cookies:
                    logged_in = True
                    break

                # For HN specifically, check for the 'user' cookie
                if platform == "hn":
                    hn_cookies = [c for c in cookies if c["name"] == "user"]
                    if hn_cookies:
                        logged_in = True
                        break

                await asyncio.sleep(poll_interval)
                elapsed += poll_interval

            if not logged_in:
                await browser.close()
                raise AuthError(
                    f"Login timeout for {platform}. Please try again.",
                    platform=platform,
                )

            # Save browser state for future use
            await context.storage_state(path=str(state_path))
            # Set secure permissions on browser state file (contains session cookies)
            os.chmod(str(state_path), 0o600)

            # Capture all cookies
            all_cookies = await context.cookies()
            cookie_dict = {c["name"]: c["value"] for c in all_cookies}

            await browser.close()
            return cookie_dict

    async def extract_api_key(
        self,
        platform: str,
        timeout: float = 120.0,
    ) -> Optional[str]:
        """Open browser to API key settings page, wait for user to generate/copy key.

        Falls back to manual paste if auto-capture fails.

        Args:
            platform: Platform name (devto, hashnode, medium).
            timeout: Max seconds to wait.

        Returns:
            The captured API key, or None if failed.
        """
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise AuthError(
                "Playwright not installed. Run: pip install playwright && playwright install chromium",
                platform=platform,
            )

        key_url = PLATFORM_KEY_URLS.get(platform)
        if not key_url:
            raise AuthError(
                f"No API key URL configured for {platform}",
                platform=platform,
            )

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=not self.headed)
            context = await browser.new_context()
            page = await context.new_page()

            await page.goto(key_url)

            # Wait for the user to generate and interact with the key
            # Monitor clipboard or DOM changes
            elapsed = 0.0
            poll_interval = 1.0
            captured_key: Optional[str] = None

            while elapsed < timeout:
                # Try to find input elements that might contain API keys
                try:
                    inputs = await page.query_selector_all(
                        'input[type="text"], input[type="password"], '
                        'input[readonly], code, pre, .api-key, '
                        '[data-testid*="key"], [data-testid*="token"]'
                    )
                    for inp in inputs:
                        value = await inp.get_attribute("value")
                        if not value:
                            value = await inp.text_content()
                        if value and len(value) > 16 and not value.startswith("http"):
                            captured_key = value.strip()
                            break
                except Exception:
                    pass

                if captured_key:
                    break

                await asyncio.sleep(poll_interval)
                elapsed += poll_interval

            await browser.close()
            return captured_key

    def has_saved_state(self, platform: str) -> bool:
        """Check if saved browser state exists for a platform."""
        return self._get_state_path(platform).exists()

    def get_state_path(self, platform: str) -> Path:
        """Get the browser state path for a platform."""
        return self._get_state_path(platform)
