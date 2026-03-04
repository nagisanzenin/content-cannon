"""Local HTTP server for OAuth callback handling."""

import asyncio
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Optional
from urllib.parse import parse_qs, urlparse


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """HTTP request handler that captures OAuth callback parameters."""

    auth_code: Optional[str] = None
    error: Optional[str] = None
    state: Optional[str] = None

    def do_GET(self) -> None:
        """Handle GET request from OAuth redirect."""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if "code" in params:
            OAuthCallbackHandler.auth_code = params["code"][0]
            OAuthCallbackHandler.state = params.get("state", [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                b"<html><body><h1>Authorization successful!</h1>"
                b"<p>You can close this window and return to the terminal.</p>"
                b"</body></html>"
            )
        elif "error" in params:
            OAuthCallbackHandler.error = params["error"][0]
            self.send_response(400)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            error_desc = params.get("error_description", ["Unknown error"])[0]
            self.wfile.write(
                f"<html><body><h1>Authorization failed</h1>"
                f"<p>{error_desc}</p></body></html>".encode()
            )
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        """Suppress default HTTP server logging."""
        pass


class LocalOAuthServer:
    """Local HTTP server for capturing OAuth callbacks."""

    def __init__(self, port: int = 9876) -> None:
        self.port = port
        self.server: Optional[HTTPServer] = None
        self._thread: Optional[Thread] = None
        self.expected_state: Optional[str] = None

    def generate_state(self) -> str:
        """Generate a cryptographically random state parameter for CSRF protection."""
        self.expected_state = secrets.token_urlsafe(32)
        return self.expected_state

    def start(self) -> str:
        """Start the local server and return the callback URL."""
        # Reset handler state
        OAuthCallbackHandler.auth_code = None
        OAuthCallbackHandler.error = None
        OAuthCallbackHandler.state = None

        self.server = HTTPServer(("localhost", self.port), OAuthCallbackHandler)
        self._thread = Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()
        return f"http://localhost:{self.port}/callback"

    def stop(self) -> None:
        """Stop the local server."""
        if self.server:
            self.server.shutdown()
            self.server = None
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    async def wait_for_callback(self, timeout: float = 120.0) -> dict[str, Optional[str]]:
        """Wait for the OAuth callback to arrive.

        Verifies the state parameter matches the expected value to prevent CSRF.

        Returns dict with 'code', 'state', and 'error' keys.
        """
        elapsed = 0.0
        poll_interval = 0.5

        while elapsed < timeout:
            if OAuthCallbackHandler.auth_code is not None:
                # Verify state parameter to prevent CSRF attacks
                if (
                    self.expected_state
                    and OAuthCallbackHandler.state != self.expected_state
                ):
                    return {
                        "code": None,
                        "state": OAuthCallbackHandler.state,
                        "error": "OAuth state mismatch -- possible CSRF attack. "
                        "Please retry the authorization.",
                    }
                return {
                    "code": OAuthCallbackHandler.auth_code,
                    "state": OAuthCallbackHandler.state,
                    "error": None,
                }
            if OAuthCallbackHandler.error is not None:
                return {
                    "code": None,
                    "state": OAuthCallbackHandler.state,
                    "error": OAuthCallbackHandler.error,
                }
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        return {
            "code": None,
            "state": None,
            "error": "Timeout waiting for OAuth callback",
        }


async def run_oauth_flow(
    authorize_url: str,
    port: int = 9876,
    timeout: float = 120.0,
) -> dict[str, Optional[str]]:
    """Run a complete OAuth flow: start server, open browser, wait for callback.

    Generates and appends a state parameter to the authorize URL for CSRF protection.

    Args:
        authorize_url: The full OAuth authorization URL with redirect_uri.
        port: Local server port.
        timeout: Seconds to wait for callback.

    Returns:
        Dict with 'code', 'state', and 'error'.
    """
    server = LocalOAuthServer(port=port)
    try:
        state = server.generate_state()
        server.start()
        # Append state parameter to authorize URL
        separator = "&" if "?" in authorize_url else "?"
        url_with_state = f"{authorize_url}{separator}state={state}"
        webbrowser.open(url_with_state)
        result = await server.wait_for_callback(timeout=timeout)
        return result
    finally:
        server.stop()
