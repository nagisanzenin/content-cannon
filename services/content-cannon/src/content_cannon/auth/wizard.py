"""CLI auth wizard orchestrating all three auth tiers."""

from typing import Optional

import click
from pydantic import BaseModel

from content_cannon.auth.fields import PLATFORM_CREDENTIAL_FIELDS
from content_cannon.auth.resolver import CREDENTIAL_MODEL_MAP
from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.constants import PLATFORM_NAMES
from content_cannon.exceptions import AuthError


class AuthWizard:
    """Interactive CLI wizard for setting up platform credentials."""

    def __init__(self, store: EncryptedCredentialStore) -> None:
        self.store = store

    def add_credentials_interactive(self, platform_name: str) -> BaseModel:
        """Interactively prompt for credentials and save them.

        Args:
            platform_name: Name of the platform to configure.

        Returns:
            The created credential model.
        """
        if platform_name not in PLATFORM_CREDENTIAL_FIELDS:
            raise AuthError(
                f"Unknown platform: {platform_name}. "
                f"Available: {', '.join(PLATFORM_NAMES)}",
                platform=platform_name,
            )

        platform_info = PLATFORM_CREDENTIAL_FIELDS[platform_name]
        click.echo(f"\nAdding credentials for {platform_info.display_name}.")
        field_names = [f.name for f in platform_info.fields]
        click.echo(f"  Required: {', '.join(field_names)}")
        click.echo(f"  Get these from: {platform_info.docs_url}\n")

        values: dict[str, str] = {}
        for field in platform_info.fields:
            if field.secret:
                value = click.prompt(
                    f"  {field.description}",
                    hide_input=True,
                )
            else:
                value = click.prompt(f"  {field.description}")
            values[field.name] = value

        # Build the credential model
        model_cls = CREDENTIAL_MODEL_MAP.get(platform_name)
        if model_cls is None:
            raise AuthError(
                f"No credential model for {platform_name}",
                platform=platform_name,
            )

        try:
            credentials = model_cls.model_validate(values)
        except Exception as e:
            raise AuthError(
                f"Invalid credentials: {e}",
                platform=platform_name,
            )

        # Save to encrypted store
        cred_store = self.store.load()
        cred_store.set_platform(platform_name, credentials)
        self.store.save(cred_store)

        return credentials

    def add_all_interactive(self) -> dict[str, bool]:
        """Run through all platforms for batch credential setup.

        Returns:
            Dict of platform_name -> success boolean.
        """
        results: dict[str, bool] = {}
        total = len(PLATFORM_NAMES)

        for i, platform_name in enumerate(PLATFORM_NAMES, 1):
            platform_info = PLATFORM_CREDENTIAL_FIELDS[platform_name]
            click.echo(
                f"\n[{i}/{total}] {platform_info.display_name}"
            )

            skip = click.confirm("  Skip this platform?", default=False)
            if skip:
                results[platform_name] = False
                click.echo("  Skipped.")
                continue

            try:
                self.add_credentials_interactive(platform_name)
                results[platform_name] = True
                click.echo(f"  Credentials saved for {platform_info.display_name}.")
            except (AuthError, click.Abort):
                results[platform_name] = False
                click.echo(f"  Failed to add credentials for {platform_info.display_name}.")

        return results
