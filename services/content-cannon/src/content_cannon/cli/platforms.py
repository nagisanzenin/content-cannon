"""Platform management CLI commands: list, test."""

import asyncio
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from content_cannon.auth.resolver import CredentialResolver
from content_cannon.auth.store import EncryptedCredentialStore
from content_cannon.cli.formatters import print_error, print_info, print_success
from content_cannon.config.loader import load_config
from content_cannon.config.paths import get_credentials_path, get_master_key_path
from content_cannon.constants import PLATFORM_NAMES


console = Console()


@click.group()
def platforms() -> None:
    """List and test platform adapters."""
    pass


@platforms.command("list")
@click.pass_context
def platforms_list(ctx: click.Context) -> None:
    """List all available platform adapters."""
    from content_cannon.adapters.registry import AdapterRegistry

    AdapterRegistry.discover_all()
    all_adapters = AdapterRegistry.all()

    config_path = ctx.obj.get("config_path")
    config = load_config(config_path)

    store = EncryptedCredentialStore(
        key_path=get_master_key_path(),
        cred_path=get_credentials_path(),
    )
    resolver = CredentialResolver(store)

    console.print("\n[bold]Available Platforms[/bold]\n")

    table = Table(show_header=True)
    table.add_column("Platform", style="bold", width=16)
    table.add_column("Type", width=10)
    table.add_column("Source", width=10)
    table.add_column("Status", width=12)
    table.add_column("Auth", width=16)

    enabled_count = 0
    disabled_count = 0

    # Show built-in platforms first
    for name in PLATFORM_NAMES:
        adapter_cls = all_adapters.get(name)
        platform_type = "API" if adapter_cls and adapter_cls.platform_type == "api" else "Browser"

        pconfig = config.platforms.get(name)
        is_enabled = pconfig.enabled if pconfig else False

        if is_enabled:
            status = "[green]enabled[/green]"
            enabled_count += 1
        else:
            status = "[dim]disabled[/dim]"
            disabled_count += 1

        has_auth = resolver.has_credentials(name)
        auth_str = "[green]configured[/green]" if has_auth else "[red]not set[/red]"

        table.add_row(name, platform_type, "built-in", status, auth_str)

    # Show plugin adapters
    for name, adapter_cls in all_adapters.items():
        if name not in PLATFORM_NAMES:
            platform_type = "API" if adapter_cls.platform_type == "api" else "Browser"
            table.add_row(name, platform_type, "plugin", "[green]enabled[/green]", "[dim]unknown[/dim]")
            enabled_count += 1

    console.print(table)
    console.print(f"\n{enabled_count + disabled_count} platforms ({enabled_count} enabled, {disabled_count} disabled)")


@platforms.command("test")
@click.argument("platform")
@click.option("--headed", is_flag=True, default=False, help="Run browser test in headed mode")
@click.pass_context
def platforms_test(ctx: click.Context, platform: str, headed: bool) -> None:
    """Test connectivity and authentication for a platform."""
    asyncio.run(_test_async(ctx, platform, headed))


async def _test_async(ctx: click.Context, platform: str, headed: bool) -> None:
    """Async platform test implementation."""
    from content_cannon.adapters.registry import AdapterRegistry

    console.print(f"\n[bold]Testing {platform} adapter...[/bold]\n")

    # Check adapter exists
    try:
        adapter_cls = AdapterRegistry.get(platform)
    except KeyError:
        print_error(f"No adapter found for '{platform}'")
        return

    adapter = adapter_cls()

    # Check credentials
    store = EncryptedCredentialStore(
        key_path=get_master_key_path(),
        cred_path=get_credentials_path(),
    )
    resolver = CredentialResolver(store)

    if not resolver.has_credentials(platform):
        print_error("No credentials configured")
        print_info(f"Fix: content-cannon auth add {platform}")
        return

    print_success("Credentials loaded")

    # Authenticate
    creds = resolver.get_credentials(platform)
    if creds:
        cred_dict = {}
        for k, v in creds.model_dump().items():
            if hasattr(v, "get_secret_value"):
                cred_dict[k] = v.get_secret_value()
            else:
                cred_dict[k] = v

        try:
            await adapter.authenticate(cred_dict)
            print_success("Authentication initialized")
        except Exception as e:
            print_error(f"Authentication failed: {e}")
            return
    else:
        print_error("Could not load credentials")
        return

    # Validate
    try:
        is_valid = await adapter.validate_credentials()
        if is_valid:
            print_success("Credential validation passed")
        else:
            print_error("Credential validation failed")
            print_info(f"Fix: content-cannon auth add {platform}")
            return
    except Exception as e:
        print_error(f"Validation error: {e}")
        return

    console.print(f"\n[bold green]All checks passed.[/bold green] {platform} adapter is ready.")
