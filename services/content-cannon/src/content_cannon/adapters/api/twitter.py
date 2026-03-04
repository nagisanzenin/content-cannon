"""Twitter/X adapter using v2 API."""

import hashlib
import hmac
import time
import base64
import urllib.parse
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from content_cannon.adapters.base import APIAdapter
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


TWITTER_API_BASE = "https://api.twitter.com"


class Adapter(APIAdapter):
    """Twitter/X adapter using v2 POST /2/tweets with thread support."""

    platform_name = "twitter"
    display_name = "Twitter/X"

    def __init__(self) -> None:
        self._api_key: Optional[str] = None
        self._api_secret: Optional[str] = None
        self._access_token: Optional[str] = None
        self._access_secret: Optional[str] = None

    async def authenticate(self, credentials: dict[str, Any]) -> None:
        """Store OAuth 1.0a credentials and create persistent HTTP client."""
        self._api_key = credentials["api_key"]
        self._api_secret = credentials["api_secret"]
        self._access_token = credentials["access_token"]
        self._access_secret = credentials["access_secret"]
        self._client = httpx.AsyncClient(timeout=15.0)

    def _generate_oauth_signature(
        self,
        method: str,
        url: str,
        params: dict[str, str],
    ) -> str:
        """Generate OAuth 1.0a signature.

        Args:
            method: HTTP method.
            url: Request URL.
            params: OAuth parameters.

        Returns:
            Base64-encoded signature string.
        """
        sorted_params = "&".join(
            f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
            for k, v in sorted(params.items())
        )
        base_string = (
            f"{method.upper()}&"
            f"{urllib.parse.quote(url, safe='')}&"
            f"{urllib.parse.quote(sorted_params, safe='')}"
        )
        signing_key = (
            f"{urllib.parse.quote(self._api_secret or '', safe='')}&"
            f"{urllib.parse.quote(self._access_secret or '', safe='')}"
        )
        signature = hmac.new(
            signing_key.encode(),
            base_string.encode(),
            hashlib.sha1,
        ).digest()
        return base64.b64encode(signature).decode()

    def _build_oauth_header(self, method: str, url: str) -> str:
        """Build the OAuth 1.0a Authorization header.

        Args:
            method: HTTP method.
            url: Request URL.

        Returns:
            Authorization header value.
        """
        import secrets

        oauth_params = {
            "oauth_consumer_key": self._api_key or "",
            "oauth_nonce": secrets.token_hex(16),
            "oauth_signature_method": "HMAC-SHA1",
            "oauth_timestamp": str(int(time.time())),
            "oauth_token": self._access_token or "",
            "oauth_version": "1.0",
        }

        signature = self._generate_oauth_signature(method, url, oauth_params)
        oauth_params["oauth_signature"] = signature

        header_parts = ", ".join(
            f'{k}="{urllib.parse.quote(v, safe="")}"'
            for k, v in sorted(oauth_params.items())
        )
        return f"OAuth {header_parts}"

    async def validate_credentials(self) -> bool:
        """Verify Twitter credentials are valid."""
        if not self._client or not all([self._api_key, self._api_secret, self._access_token, self._access_secret]):
            return False

        url = f"{TWITTER_API_BASE}/2/users/me"
        auth_header = self._build_oauth_header("GET", url)

        try:
            response = await self._client.get(
                url,
                headers={"Authorization": auth_header},
            )
            return response.status_code == 200
        except Exception:
            return False

    async def _post_tweet(
        self,
        text: str,
        reply_to: Optional[str] = None,
    ) -> dict[str, Any]:
        """Post a single tweet using the persistent HTTP client.

        Args:
            text: Tweet text.
            reply_to: Optional tweet ID to reply to (for threads).

        Returns:
            API response data.

        Raises:
            Exception: If the client is not initialized or the API returns an error.
        """
        if not self._client:
            raise Exception("HTTP client not initialized. Call authenticate() first.")

        url = f"{TWITTER_API_BASE}/2/tweets"
        auth_header = self._build_oauth_header("POST", url)

        payload: dict[str, Any] = {"text": text}
        if reply_to:
            payload["reply"] = {"in_reply_to_tweet_id": reply_to}

        response = await self._client.post(
            url,
            json=payload,
            headers={
                "Authorization": auth_header,
                "Content-Type": "application/json",
            },
        )

        if response.status_code in (200, 201):
            return response.json()
        else:
            raise Exception(
                f"Twitter API error {response.status_code}: "
                f"{self._sanitize_error(response.text)}"
            )

    async def publish(self, content: GeneratedContent) -> PublishResult:
        """Publish tweet or thread to Twitter/X."""
        if not self._api_key:
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message="Not authenticated. Call authenticate() first.",
                error_code="AUTH_FAILED",
                retryable=False,
            )

        try:
            if content.thread and len(content.thread) > 1:
                # Post a thread
                first_tweet = content.thread[0]
                result = await self._post_tweet(first_tweet.text)
                tweet_id = result.get("data", {}).get("id")
                first_tweet_id = tweet_id

                for tweet in content.thread[1:]:
                    result = await self._post_tweet(tweet.text, reply_to=tweet_id)
                    tweet_id = result.get("data", {}).get("id")

                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=f"https://twitter.com/i/status/{first_tweet_id}",
                    platform_post_id=first_tweet_id,
                    published_at=datetime.now(timezone.utc),
                    metadata={"thread_length": str(len(content.thread))},
                )
            else:
                # Single tweet
                text = content.body[:280]
                result = await self._post_tweet(text)
                tweet_id = result.get("data", {}).get("id")

                return PublishResult(
                    platform_name=self.platform_name,
                    success=True,
                    post_url=f"https://twitter.com/i/status/{tweet_id}",
                    platform_post_id=tweet_id,
                    published_at=datetime.now(timezone.utc),
                )

        except Exception as e:
            error_str = self._sanitize_error(str(e))
            retryable = "429" in error_str or "rate" in error_str.lower()
            return PublishResult(
                platform_name=self.platform_name,
                success=False,
                error_message=error_str,
                error_code="RATE_LIMIT" if retryable else "PUBLISH_FAILED",
                retryable=retryable,
            )

    def preview(self, content: GeneratedContent) -> str:
        """Return Rich-formatted preview string."""
        if content.thread and len(content.thread) > 1:
            lines = []
            for tweet in content.thread:
                lines.append(f"[bold]Tweet {tweet.position}/{len(content.thread)}[/bold] ({len(tweet.text)} chars):")
                lines.append(tweet.text)
                lines.append("")
            lines.append(f"[dim]Total: {len(content.thread)} tweets | {content.char_count} chars[/dim]")
            return "\n".join(lines)
        else:
            text = content.body[:280]
            return f"{text}\n\n[dim]{len(text)} chars[/dim]"
