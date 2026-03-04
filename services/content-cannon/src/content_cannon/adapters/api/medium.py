"""Medium adapter using REST API."""

from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


MEDIUM_API_BASE = "https://api.medium.com/v1"


class Adapter(APIAdapter):
    """Medium adapter using REST POST /v1/users/{id}/posts."""

    platform_name = "medium"
    display_name = "Medium"

    def __init__(self) -> None:
        self._token: Optional[str] = None
        self._client: Optional[httpx.AsyncClient] = None
        self._user_id: Optional[str] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Authenticate with Medium integration token."""
        self._token = credentials["integration_token"]
        self._client = httpx.AsyncClient(
            base_url=MEDIUM_API_BASE,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=30.0,
        )

        # Get user ID
        try:
            response = await self._client.get("/me")
            if response.status_code == 200:
                data = response.json()
                self._user_id = data.get("data", {}).get("id")
        except Exception:
            pass

    async def validate_credentials(self) -> bool:
        """Verify Medium token is valid."""
        if not self._client:
            return False

        try:
            response = await self._client.get("/me")
            return response.status_code == 200
        except Exception:
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish article to Medium."""
        if not self._client or not self._user_id:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated. Call authenticate() first.",
                error_code="AUTH_FAILED",
                retryable=False,
            )

        payload: dict[str, Any] = {
            "title": content.title or "Untitled",
            "contentFormat": "markdown",
            "content": content.body,
            "publishStatus": content.metadata.get("publish_status", "draft"),
            "tags": content.tags[:5],  # Medium max 5 tags
        }

        if content.canonical_url:
            payload["canonicalUrl"] = str(content.canonical_url)

        try:
            response = await self._client.post(
                f"/users/{self._user_id}/posts",
                json=payload,
            )

            if response.status_code in (200, 201):
                data = response.json().get("data", {})
                post_url = data.get("url", "")

                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=post_url if post_url else None,
                    platform_post_id=data.get("id", ""),
                    published_at=datetime.now(timezone.utc),
                    metadata={
                        "publishStatus": data.get("publishStatus", ""),
                    },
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
        title = content.title or "Untitled"
        tags = ", ".join(content.tags[:5]) if content.tags else "none"
        status = content.metadata.get("publish_status", "draft")

        lines = [
            f"[bold]Title:[/bold] {title}",
            "",
            content.body[:500],
        ]
        if len(content.body) > 500:
            lines.append("...")
        lines.extend([
            "",
            f"[dim]Tags: {tags} | Status: {status}[/dim]",
        ])

        return "\n".join(lines)
