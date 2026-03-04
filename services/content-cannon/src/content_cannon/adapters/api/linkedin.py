"""LinkedIn adapter using REST API."""

from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


LINKEDIN_API_BASE = "https://api.linkedin.com"


class Adapter(APIAdapter):
    """LinkedIn adapter using REST POST /v2/posts."""

    platform_name = "linkedin"
    display_name = "LinkedIn"

    def __init__(self) -> None:
        self._access_token: Optional[str] = None
        self._client: Optional[httpx.AsyncClient] = None
        self._person_urn: Optional[str] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Authenticate with LinkedIn OAuth2 access token."""
        self._access_token = credentials["access_token"]
        self._client = httpx.AsyncClient(
            base_url=LINKEDIN_API_BASE,
            headers={
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/json",
                "X-Restli-Protocol-Version": "2.0.0",
                "LinkedIn-Version": "202401",
            },
            timeout=30.0,
        )

        # Get the user's URN for posting
        try:
            response = await self._client.get("/v2/userinfo")
            if response.status_code == 200:
                data = response.json()
                sub = data.get("sub")
                if sub:
                    self._person_urn = f"urn:li:person:{sub}"
        except Exception:
            pass

    async def validate_credentials(self) -> bool:
        """Verify LinkedIn access token is valid."""
        if not self._client:
            return False

        try:
            response = await self._client.get("/v2/userinfo")
            return response.status_code == 200
        except Exception:
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish a post to LinkedIn."""
        if not self._client or not self._person_urn:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated. Call authenticate() first.",
                error_code="AUTH_FAILED",
                retryable=False,
            )

        # Build the post body
        post_text = content.body
        if content.title:
            post_text = f"{content.title}\n\n{content.body}"

        payload = {
            "author": self._person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": post_text,
                    },
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC",
            },
        }

        # If there's a canonical URL, add it as a link attachment
        if content.canonical_url:
            payload["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "ARTICLE"
            payload["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
                {
                    "status": "READY",
                    "originalUrl": str(content.canonical_url),
                }
            ]

        try:
            response = await self._client.post("/v2/ugcPosts", json=payload)

            if response.status_code in (200, 201):
                data = response.json()
                post_id = data.get("id", "")
                # Construct post URL
                post_url = f"https://www.linkedin.com/feed/update/{post_id}/"

                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=post_url,
                    platform_post_id=post_id,
                    published_at=datetime.now(timezone.utc),
                )
            else:
                return PublishResult(
                    platform_name=self.platform_name,
                    success=False,
                    error_message=f"HTTP {response.status_code}: {self._sanitize_error(response.text)}",
                    error_code=str(response.status_code),
                    retryable=response.status_code == 429,
                )

        except Exception as e:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message=self._sanitize_error(str(e)),
                error_code="EXCEPTION",
                retryable=True,
            )

    def preview(self, content: GeneratedContent) -> str:
        """Return Rich-formatted preview string."""
        text = content.body
        if content.title:
            text = f"[bold]{content.title}[/bold]\n\n{content.body}"

        lines = [text[:500]]
        if len(text) > 500:
            lines.append("...")

        if content.canonical_url:
            lines.extend(["", f"[dim]Link: {content.canonical_url}[/dim]"])

        lines.append(f"\n[dim]Visibility: PUBLIC | {len(text)} chars[/dim]")

        return "\n".join(lines)
