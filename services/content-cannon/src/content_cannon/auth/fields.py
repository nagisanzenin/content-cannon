"""Per-platform credential field definitions."""

from dataclasses import dataclass


@dataclass
class CredentialFieldInfo:
    """Information about a single credential field."""

    name: str
    description: str
    secret: bool = True
    required: bool = True


@dataclass
class PlatformCredentialInfo:
    """Credential requirements for a platform."""

    platform_name: str
    display_name: str
    fields: list[CredentialFieldInfo]
    docs_url: str
    auth_type: str  # "oauth", "api_key", "token", "session"


PLATFORM_CREDENTIAL_FIELDS: dict[str, PlatformCredentialInfo] = {
    "reddit": PlatformCredentialInfo(
        platform_name="reddit",
        display_name="Reddit",
        fields=[
            CredentialFieldInfo("client_id", "OAuth2 Client ID"),
            CredentialFieldInfo("client_secret", "OAuth2 Client Secret"),
            CredentialFieldInfo("username", "Reddit username", secret=False),
            CredentialFieldInfo("password", "Reddit password"),
        ],
        docs_url="https://www.reddit.com/prefs/apps",
        auth_type="oauth",
    ),
    "devto": PlatformCredentialInfo(
        platform_name="devto",
        display_name="Dev.to",
        fields=[
            CredentialFieldInfo("api_key", "API Key"),
        ],
        docs_url="https://dev.to/settings/extensions",
        auth_type="api_key",
    ),
    "twitter": PlatformCredentialInfo(
        platform_name="twitter",
        display_name="Twitter/X",
        fields=[
            CredentialFieldInfo("api_key", "API Key (Consumer Key)"),
            CredentialFieldInfo("api_secret", "API Secret (Consumer Secret)"),
            CredentialFieldInfo("access_token", "Access Token"),
            CredentialFieldInfo("access_secret", "Access Token Secret"),
        ],
        docs_url="https://developer.twitter.com",
        auth_type="oauth",
    ),
    "linkedin": PlatformCredentialInfo(
        platform_name="linkedin",
        display_name="LinkedIn",
        fields=[
            CredentialFieldInfo("access_token", "OAuth2 Access Token"),
        ],
        docs_url="https://linkedin.com/developers",
        auth_type="oauth",
    ),
    "hashnode": PlatformCredentialInfo(
        platform_name="hashnode",
        display_name="Hashnode",
        fields=[
            CredentialFieldInfo("api_token", "Personal Access Token"),
            CredentialFieldInfo(
                "publication_id", "Publication ID", secret=False
            ),
        ],
        docs_url="https://hashnode.com/settings/developer",
        auth_type="api_key",
    ),
    "medium": PlatformCredentialInfo(
        platform_name="medium",
        display_name="Medium",
        fields=[
            CredentialFieldInfo("integration_token", "Integration Token"),
        ],
        docs_url="https://medium.com/me/settings",
        auth_type="token",
    ),
    "hn": PlatformCredentialInfo(
        platform_name="hn",
        display_name="Hacker News",
        fields=[
            CredentialFieldInfo("username", "HN username", secret=False),
            CredentialFieldInfo("password", "HN password"),
        ],
        docs_url="https://news.ycombinator.com",
        auth_type="session",
    ),
    "producthunt": PlatformCredentialInfo(
        platform_name="producthunt",
        display_name="Product Hunt",
        fields=[
            CredentialFieldInfo("email", "Email address", secret=False),
            CredentialFieldInfo("password", "Password"),
        ],
        docs_url="https://producthunt.com",
        auth_type="session",
    ),
    "lobsters": PlatformCredentialInfo(
        platform_name="lobsters",
        display_name="Lobsters",
        fields=[
            CredentialFieldInfo("email", "Email address", secret=False),
            CredentialFieldInfo("password", "Password"),
        ],
        docs_url="https://lobste.rs",
        auth_type="session",
    ),
    "indiehackers": PlatformCredentialInfo(
        platform_name="indiehackers",
        display_name="IndieHackers",
        fields=[
            CredentialFieldInfo("email", "Email address", secret=False),
            CredentialFieldInfo("password", "Password"),
        ],
        docs_url="https://indiehackers.com",
        auth_type="session",
    ),
}
