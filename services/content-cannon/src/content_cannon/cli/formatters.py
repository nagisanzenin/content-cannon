"""Rich output formatters for terminal display."""

from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from content_cannon.models.campaign import Campaign
from content_cannon.models.content import GeneratedContent
from content_cannon.models.publish import PublishResult


console = Console()


def format_preview_panel(
    platform_name: str,
    display_name: str,
    content: GeneratedContent,
    preview_text: str,
) -> Panel:
    """Create a Rich Panel for content preview.

    Args:
        platform_name: Platform identifier.
        display_name: Human-readable platform name.
        content: The generated content.
        preview_text: Pre-formatted preview text from the adapter.

    Returns:
        Rich Panel object.
    """
    return Panel(
        preview_text,
        title=f" {display_name} ",
        subtitle=f"{content.char_count} chars | {content.format_type}",
        border_style="cyan",
        padding=(1, 2),
    )


def format_results_table(results: list[PublishResult]) -> Table:
    """Create a Rich Table for publish results.

    Args:
        results: List of PublishResult objects.

    Returns:
        Rich Table object.
    """
    table = Table(show_header=False, padding=(0, 2))
    table.add_column("Platform", style="bold", width=16)
    table.add_column("Status", width=3)
    table.add_column("Details")
    table.add_column("Time", justify="right", width=8)

    for result in results:
        if result.success:
            status = "[green]OK[/green]"
            details = str(result.post_url) if result.post_url else "Published"
        else:
            status = "[red]X[/red]"
            details = f"[red]{result.error_message or 'Unknown error'}[/red]"

        time_str = f"({result.duration_seconds:.1f}s)"

        table.add_row(
            result.platform_name,
            status,
            details,
            f"[dim]{time_str}[/dim]",
        )

    return table


def format_campaign_table(campaigns: list[Campaign]) -> Table:
    """Create a Rich Table for campaign listing.

    Args:
        campaigns: List of Campaign objects.

    Returns:
        Rich Table object.
    """
    table = Table(title="Campaigns (most recent first)")
    table.add_column("ID", style="bold", width=8)
    table.add_column("Date", width=12)
    table.add_column("Topic", width=30)
    table.add_column("Platforms", width=12)
    table.add_column("Status", width=10)

    for campaign in campaigns:
        date_str = campaign.created_at.strftime("%Y-%m-%d")
        topic_name = campaign.topic_knowledge.name[:28]

        success = campaign.success_count
        total = campaign.total_platforms
        platforms_str = f"{success}/{total}"

        status_colors = {
            "success": "green",
            "partial": "yellow",
            "failed": "red",
            "draft": "dim",
            "publishing": "blue",
        }
        color = status_colors.get(campaign.status.value, "white")
        status_str = f"[{color}]{campaign.status.value}[/{color}]"

        table.add_row(
            campaign.campaign_id,
            date_str,
            topic_name,
            platforms_str,
            status_str,
        )

    return table


def format_credential_table(
    credential_info: dict[str, dict],
) -> Table:
    """Create a Rich Table for credential listing.

    Args:
        credential_info: Dict of platform -> info dict with 'fields', 'source'.

    Returns:
        Rich Table object.
    """
    table = Table(title="Configured Credentials")
    table.add_column("Platform", style="bold", width=16)
    table.add_column("Fields", width=40)
    table.add_column("Source", width=12)

    for platform, info in credential_info.items():
        fields = info.get("fields", "-")
        source = info.get("source", "-")

        source_style = {
            "encrypted": "[green]encrypted[/green]",
            "env vars": "[blue]env vars[/blue]",
            "not set": "[dim]-[/dim]",
        }
        styled_source = source_style.get(source, source)

        table.add_row(platform, fields, styled_source)

    return table


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"  [green]OK[/green] {message}")


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"  [red]X[/red] {message}")


def print_info(message: str) -> None:
    """Print an info message."""
    console.print(f"  [cyan]>[/cyan] {message}")


def print_warning(message: str) -> None:
    """Print a warning message."""
    console.print(f"  [yellow]![/yellow] {message}")
