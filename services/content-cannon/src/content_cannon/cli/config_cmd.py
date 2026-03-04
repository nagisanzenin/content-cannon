"""Config management CLI commands: init, show."""

from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from content_cannon.cli.formatters import print_error, print_info, print_success
from content_cannon.config.defaults import generate_default_config_yaml
from content_cannon.config.loader import load_config, save_config
from content_cannon.config.paths import (
    ensure_directories,
    get_browser_state_dir,
    get_campaigns_dir,
    get_config_dir,
    get_config_path,
)


console = Console()


@click.group("config")
def config() -> None:
    """Initialize and manage configuration."""
    pass


@config.command("init")
@click.option("--force", is_flag=True, default=False, help="Overwrite existing configuration")
@click.pass_context
def config_init(ctx: click.Context, force: bool) -> None:
    """Initialize Content Cannon configuration.

    Creates ~/.content-cannon/ directory with default config and encryption key.
    """
    from content_cannon.auth.store import EncryptedCredentialStore

    config_dir = get_config_dir()
    config_path = get_config_path()

    # Check if already initialized
    if config_path.exists() and not force:
        console.print(
            f"\nConfiguration already exists at {config_path}.\n"
            "Use --force to overwrite."
        )
        return

    console.print("\n[bold]Initializing Content Cannon...[/bold]")

    # Create directories
    ensure_directories()
    print_success(f"Created: {config_dir}/")

    # Write default config
    config_yaml = generate_default_config_yaml()
    save_config(config_yaml)
    print_success(f"Created: {config_path}")

    # Generate master key
    store = EncryptedCredentialStore()
    key_path = store.generate_key(force=force)
    print_success(f"Created: {key_path} (0600)")

    # Ensure campaign and browser state dirs
    campaigns_dir = get_campaigns_dir()
    campaigns_dir.mkdir(parents=True, exist_ok=True)
    print_success(f"Created: {campaigns_dir}/")

    browser_dir = get_browser_state_dir()
    browser_dir.mkdir(parents=True, exist_ok=True)
    print_success(f"Created: {browser_dir}/")

    console.print("\n[bold green]Configuration initialized.[/bold green] Next steps:")
    console.print(f"  1. Edit config: {config_path}")
    console.print("  2. Add credentials: content-cannon auth add reddit")
    console.print("  3. Test a platform: content-cannon platforms test reddit")
    console.print('  4. Fire away: content-cannon fire "Your topic here"')


@config.command("show")
@click.option(
    "--format", "output_format",
    type=click.Choice(["rich", "yaml", "json"]),
    default="rich",
    help="Output format",
)
@click.pass_context
def config_show(ctx: click.Context, output_format: str) -> None:
    """Show current configuration."""
    import json
    import yaml

    config_path = ctx.obj.get("config_path")
    app_config = load_config(config_path)

    if output_format == "yaml":
        data = app_config.model_dump()
        # Convert platform configs back to simple dicts
        for name, pconfig in data.get("platforms", {}).items():
            if hasattr(pconfig, "model_dump"):
                data["platforms"][name] = pconfig.model_dump()
        click.echo(yaml.dump(data, default_flow_style=False, sort_keys=False))
        return

    if output_format == "json":
        click.echo(app_config.model_dump_json(indent=2))
        return

    # Rich format
    actual_path = config_path or get_config_path()
    console.print(f"\n[bold]Configuration:[/bold] {actual_path}\n")

    # LLM section
    console.print("  [bold]LLM Provider[/bold]")
    console.print(f"  Provider:     {app_config.llm.provider}")
    console.print(f"  Model:        {app_config.llm.model}")
    console.print(f"  Temperature:  {app_config.llm.temperature}")
    console.print(f"  Max Tokens:   {app_config.llm.max_tokens}")

    # Platforms section
    enabled = sum(1 for p in app_config.platforms.values() if p.enabled)
    disabled = len(app_config.platforms) - enabled

    console.print(f"\n  [bold]Platforms[/bold] ({enabled} enabled, {disabled} disabled)")

    for name, pconfig in app_config.platforms.items():
        status = "[green]OK[/green]" if pconfig.enabled else "[dim]X[/dim]"
        settings_str = ""

        # Extract some settings for display
        settings = pconfig.settings
        if isinstance(settings, dict):
            if "subreddits" in settings:
                subs = ", ".join(settings["subreddits"])
                settings_str = f"subreddits: {subs}"
            elif "tags" in settings:
                tags = ", ".join(settings["tags"][:3])
                settings_str = f"tags: {tags}"
            elif "thread" in settings:
                settings_str = f"thread: {settings['thread']}"
        elif hasattr(settings, "model_dump"):
            d = settings.model_dump()
            parts = []
            for k, v in d.items():
                if v is not None and v != [] and v != {}:
                    parts.append(f"{k}: {v}")
            settings_str = " | ".join(parts[:2])

        if settings_str:
            console.print(f"  {status} {name:16s} {settings_str}")
        else:
            console.print(f"  {status} {name:16s} (default settings)")
