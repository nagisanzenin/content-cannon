"""Auth management CLI commands: add, verify, list."""

import asyncio
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from content_cannon.auth.fields import PLATFORM_CREDENTIAL_FIELDS
from content_cannon.auth.resolver import CredentialResolver
from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.auth.wizard import AuthWizard
from content_cannon.cli.formatters import print_error, print_info, print_success
from content_cannon.config.paths import get_credentials_path, get_master_key_path
from content_cannon.constants import PLATFORM_NAMES


console = Console()


def _get_store() -> EncryptedCredentialStore:
    """Create credential store instance."""
    return EncryptedCredentialStore(
        key_path=get_master_key_path(),
        cred_path=get_credentials_path(),
    )


@click.group()
def auth() -> None:
    """Manage platform credentials."""
    pass


@auth.command("add")
@click.argument("platform", required=False)
@click.option("--all", "add_all", is_flag=True, default=False, help="Add credentials for all platforms")
@click.pass_context
def auth_add(ctx: click.Context, platform: Optional[str], add_all: bool) -> None:
    """Add or update credentials for a platform.

    PLATFORM: reddit, devto, twitter, linkedin, hashnode, medium, hn,
    producthunt, lobsters, indiehackers
    """
    store = _get_store()

    # Ensure master key exists
    if not store.has_key():
        store.generate_key()
        print_info("Generated encryption key.")

    wizard = AuthWizard(store)

    if add_all:
        results = wizard.add_all_interactive()
        success = sum(1 for v in results.values() if v)
        total = len(results)
        console.print(f"\n{success}/{total} platforms configured.")
        return

    if not platform:
        console.print("Specify a platform or use --all. Available platforms:")
        for name in PLATFORM_NAMES:
            info = PLATFORM_CREDENTIAL_FIELDS.get(name)
            display = info.display_name if info else name
            console.print(f"  {name:16s} ({display})")
        return

    if platform not in PLATFORM_NAMES:
        print_error(f"Unknown platform: {platform}")
        print_info(f"Available: {', '.join(PLATFORM_NAMES)}")
        return

    try:
        wizard.add_credentials_interactive(platform)
        print_success(f"Credentials saved for {platform}.")
    except Exception as e:
        print_error(f"Failed: {e}")


@auth.command("verify")
@click.argument("platform", required=False)
@click.pass_context
def auth_verify(ctx: click.Context, platform: Optional[str]) -> None:
    """Verify stored credentials are valid.

    Verifies all platforms if PLATFORM is omitted.
    """
    asyncio.run(_verify_async(platform))


async def _verify_async(platform: Optional[str]) -> None:
    """Async credential verification."""
    store = _get_store()
    resolver = CredentialResolver(store)

    from content_cannon.adapters.registry import AdapterRegistry

    platforms_to_check = [platform] if platform else PLATFORM_NAMES

    console.print("\n[bold]Verifying credentials...[/bold]\n")

    table = Table(show_header=True)
    table.add_column("Platform", style="bold", width=16)
    table.add_column("Status", width=10)
    table.add_column("Identity", width=24)

    valid_count = 0
    invalid_count = 0
    not_set_count = 0

    for pname in platforms_to_check:
        if not resolver.has_credentials(pname):
            table.add_row(pname, "[dim]not set[/dim]", "[dim]-[/dim]")
            not_set_count += 1
            continue

        try:
            adapter_cls = AdapterRegistry.get(pname)
            adapter = adapter_cls()

            creds = resolver.get_credentials(pname)
            if creds:
                cred_dict = {}
                for k, v in creds.model_dump().items():
                    if hasattr(v, "get_secret_value"):
                        cred_dict[k] = v.get_secret_value()
                    else:
                        cred_dict[k] = v
                await adapter.authenticate(cred_dict)
                is_valid = await adapter.validate_credentials()
            else:
                is_valid = False

            if is_valid:
                table.add_row(pname, "[green]valid[/green]", "Authenticated")
                valid_count += 1
            else:
                table.add_row(pname, "[red]INVALID[/red]", "Check credentials")
                invalid_count += 1

        except Exception as e:
            table.add_row(pname, "[red]ERROR[/red]", str(e)[:30])
            invalid_count += 1

    console.print(table)

    total_configured = valid_count + invalid_count
    console.print(
        f"\n{total_configured} configured, {valid_count} valid, "
        f"{invalid_count} invalid, {not_set_count} not configured"
    )


@auth.command("list")
@click.pass_context
def auth_list(ctx: click.Context) -> None:
    """List configured platform credentials (field names only, never values)."""
    store = _get_store()
    resolver = CredentialResolver(store)

    console.print("\n[bold]Configured Credentials[/bold]")
    console.print("  [dim](values are encrypted -- showing field names only)[/dim]\n")

    table = Table(show_header=True)
    table.add_column("Platform", style="bold", width=16)
    table.add_column("Fields", width=42)
    table.add_column("Source", width=12)

    enc_count = 0
    env_count = 0
    none_count = 0

    for pname in PLATFORM_NAMES:
        source = resolver.get_credential_source(pname)
        info = PLATFORM_CREDENTIAL_FIELDS.get(pname)

        if source == "not set":
            table.add_row(pname, "[dim]-[/dim]", "[dim]-[/dim]")
            none_count += 1
        else:
            if info:
                field_names = ", ".join(f.name for f in info.fields)
            else:
                field_names = "configured"

            source_style = (
                "[green]encrypted[/green]" if source == "encrypted"
                else "[blue]env vars[/blue]"
            )
            table.add_row(pname, field_names, source_style)

            if source == "encrypted":
                enc_count += 1
            elif source == "env vars":
                env_count += 1

    console.print(table)
    console.print(
        f"\n{enc_count} via encrypted store, "
        f"{env_count} via environment variables, "
        f"{none_count} not configured"
    )
