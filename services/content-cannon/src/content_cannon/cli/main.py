"""Root CLI group with global options and entry point."""

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from content_cannon import __version__
from content_cannon.cli.auth import auth
from content_cannon.cli.campaign import campaign
from content_cannon.cli.config_cmd import config
from content_cannon.cli.fire import fire
from content_cannon.cli.platforms import platforms
from content_cannon.cli.preview import preview


console = Console()


@click.group()
@click.option(
    "--config",
    "config_path",
    type=click.Path(exists=False),
    default=None,
    help="Path to config file [default: ~/.content-cannon/config.yaml]",
)
@click.option("-v", "--verbose", is_flag=True, default=False, help="Enable verbose output")
@click.option("-q", "--quiet", is_flag=True, default=False, help="Suppress non-error output")
@click.option("--no-color", is_flag=True, default=False, help="Disable colored output")
@click.version_option(version=__version__, prog_name="Content Cannon")
@click.pass_context
def cli(
    ctx: click.Context,
    config_path: Optional[str],
    verbose: bool,
    quiet: bool,
    no_color: bool,
) -> None:
    """Cross-platform content distribution from your terminal."""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = Path(config_path) if config_path else None
    ctx.obj["verbose"] = verbose
    ctx.obj["quiet"] = quiet
    ctx.obj["no_color"] = no_color

    if no_color:
        console.no_color = True


# Register subcommands
cli.add_command(fire)
cli.add_command(preview)
cli.add_command(auth)
cli.add_command(campaign)
cli.add_command(config)
cli.add_command(platforms)


def main() -> None:
    """Entry point for the CLI."""
    cli(obj={})


if __name__ == "__main__":
    main()
