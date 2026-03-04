"""Hashnode adapter using GraphQL API."""

from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


HASHNODE_API_URL = "https://gql.hashnode.com"

CREATE_POST_MUTATION = """
mutation PublishPost($input: PublishPostInput!) {
    publishPost(input: $input) {
        post {
            id
            title
            slug
            url
        }
    }
}
"""


class Adapter(APIAdapter):
    """Hashnode adapter using GraphQL publishPost mutation."""

    platform_name = "hashnode"
    display_name = "Hashnode"

    def __init__(self) -> None:
        self._api_token: Optional[str] = None
        self._publication_id: Optional[str] = None
        self._client: Optional[httpx.AsyncClient] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Authenticate with Hashnode Personal Access Token."""
        self._api_token = credentials["api_token"]
        self._publication_id = credentials.get("publication_id")
        self._client = httpx.AsyncClient(
            headers={
                "Authorization": self._api_token,
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    async def validate_credentials(self) -> bool:
        """Verify Hashnode token is valid."""
        if not self._client:
            return False

        query = """
        query {
            me {
                id
                username
            }
        }
        """

        try:
            response = await self._client.post(
                HASHNODE_API_URL,
                json={"query": query},
            )
            if response.status_code == 200:
                data = response.json()
                return data.get("data", {}).get("me") is not None
            return False
        except Exception:
            return False

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish a blog post to Hashnode via GraphQL."""
        if not self._client:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated. Call authenticate() first.",
                error_code="AUTH_FAILED",
                retryable=False,
            )

        if not self._publication_id:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Publication ID not configured. Set hashnode.publication_id in credentials.",
                error_code="CONFIG_MISSING",
                retryable=False,
            )

        variables: dict[str, Any] = {
            "input": {
                "title": content.title or "Untitled",
                "contentMarkdown": content.body,
                "publicationId": self._publication_id,
                "tags": [
                    {"slug": tag.lower().replace(" ", "-"), "name": tag}
                    for tag in content.tags[:5]
                ],
            }
        }

        if content.canonical_url:
            variables["input"]["originalArticleURL"] = str(content.canonical_url)

        try:
            response = await self._client.post(
                HASHNODE_API_URL,
                json={
                    "query": CREATE_POST_MUTATION,
                    "variables": variables,
                },
            )

            if response.status_code == 200:
                data = response.json()
                errors = data.get("errors")
                if errors:
                    error_msg = self._sanitize_error(
                        errors[0].get("message", "Unknown GraphQL error")
                    )
                    return PublishResult(
                        platform_name=self.platform_name,
                        success=False,
                        error_message=error_msg,
                        error_code="GRAPHQL_ERROR",
                        retryable=False,
                    )

                post = data.get("data", {}).get("publishPost", {}).get("post", {})
                post_url = post.get("url", "")
                post_id = post.get("id", "")

                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=post_url if post_url else None,
                    platform_post_id=post_id,
                    published_at=datetime.now(timezone.utc),
                    metadata={"slug": post.get("slug", "")},
                )
            else:
                return PublishResult(
                    platform_name=self.platform_name,
                    success=False,
                    error_message=f"HTTP {response.status_code}: {self._sanitize_error(response.text)}",
                    error_code=str(response.status_code),
                    retryable=response.status_code >= 500,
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
