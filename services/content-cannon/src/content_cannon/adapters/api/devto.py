"""Dev.to adapter using REST API."""

from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


DEVTO_API_BASE = "https://dev.to/api"


class Adapter(APIAdapter):
    """Dev.to adapter using REST POST /api/articles."""

    platform_name = "devto"
    display_name = "Dev.to"

    def __init__(self) -> None:
        self._api_key: Optional[str] = None
        self._client: Optional[httpx.AsyncClient] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Authenticate with Dev.to API key."""
        self._api_key = credentials["api_key"]
        self._client = httpx.AsyncClient(
            base_url=DEVTO_API_BASE,
            headers={
                "api-key": self._api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=30.0,
        )

    async def validate_credentials(self) -> bool:
        """Verify Dev.to API key is valid."""
        if not self._client:
            return False

        try:
            response = await self._client.get("/users/me")
            return response.status_code == 200
        except Exception:
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish article to Dev.to via REST API."""
        if not self._client:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated. Call authenticate() first.",
                error_code="AUTH_FAILED",
                retryable=False,
            )

        article_data: dict[str, Any] = {
            "article": {
                "title": content.title or "Untitled",
                "body_markdown": content.body,
                "published": True,
                "tags": content.tags[:4],  # Dev.to max 4 tags
            }
        }

        if content.canonical_url:
            article_data["article"]["canonical_url"] = str(content.canonical_url)

        try:
            response = await self._client.post("/articles", json=article_data)

            if response.status_code in (200, 201):
                data = response.json()
                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=data.get("url"),
                    platform_post_id=str(data.get("id", "")),
                    published_at=datetime.now(timezone.utc),
                    metadata={
                        "slug": data.get("slug", ""),
                        "reading_time_minutes": str(data.get("reading_time_minutes", 0)),
                    },
                )
            else:
                error_text = self._sanitize_error(response.text)
                retryable = response.status_code == 429
                return PublishResult(
                    platform_name=self.platform_name,
                    success=False,
                    error_message=f"HTTP {response.status_code}: {error_text}",
                    error_code=str(response.status_code),
                    retryable=retryable,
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
        tags = ", ".join(content.tags[:4]) if content.tags else "none"

        lines = [
            f"[bold]Title:[/bold] {title}",
            "",
            content.body[:500],
        ]
        if len(content.body) > 500:
            lines.append("...")
        lines.extend([
            "",
            f"[dim]Tags: {tags}[/dim]",
        ])
        if content.canonical_url:
            lines.append(f"[dim]Canonical: {content.canonical_url}[/dim]")

        return "\n".join(lines)
