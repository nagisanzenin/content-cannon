"""Campaign management CLI commands: list, retry."""

import asyncio
from typing import Optional

import click
from rich.console import Console

from content_cannon.campaigns.manager import CampaignManager
from content_cannon.cli.formatters import (
    format_campaign_table,
    format_results_table,
    print_error,
    print_info,
    print_success,
)


console = Console()


@click.group()
def campaign() -> None:
    """View and manage past campaigns."""
    pass


@campaign.command("list")
@click.option("--limit", default=20, help="Number of campaigns to show")
@click.option(
    "--status",
    "status_filter",
    type=click.Choice(["all", "success", "partial", "failed", "draft"]),
    default="all",
    help="Filter by status",
)
@click.pass_context
def campaign_list(ctx: click.Context, limit: int, status_filter: str) -> None:
    """List past campaigns."""
    manager = CampaignManager()
    campaigns = manager.list_campaigns(limit=limit, status_filter=status_filter)

    if not campaigns:
        console.print("\nNo campaigns found.")
        return

    table = format_campaign_table(campaigns)
    console.print()
    console.print(table)
    console.print(f"\n{len(campaigns)} campaigns found")


@campaign.command("retry")
@click.argument("campaign_id")
@click.option("--platform", "platform_names", multiple=True, help="Retry specific platform(s) only")
@click.option("--regenerate", is_flag=True, default=False, help="Regenerate content before retrying")
@click.pass_context
def campaign_retry(
    ctx: click.Context,
    campaign_id: str,
    platform_names: tuple[str, ...],
    regenerate: bool,
) -> None:
    """Retry failed platforms from a previous campaign."""
    asyncio.run(_retry_async(ctx, campaign_id, platform_names, regenerate))


async def _retry_async(
    ctx: click.Context,
    campaign_id: str,
    platform_names: tuple[str, ...],
    regenerate: bool,
) -> None:
    """Async retry implementation."""
    from content_cannon.auth.resolver import CredentialResolver
    from content_cannon.auth.store import EncryptedCredentialStore
    from content_cannon.config.loader import load_config
    from content_cannon.config.paths import get_credentials_path, get_master_key_path
    from content_cannon.core.engine import ContentEngine
    from content_cannon.llm.factory import create_provider

    manager = CampaignManager()

    try:
        campaign_obj = manager.load(campaign_id)
    except Exception as e:
        print_error(f"Campaign not found: {e}")
        return

    console.print(f"\n[bold]Loading campaign {campaign_id}...[/bold]")
    console.print(f"  Topic: {campaign_obj.topic_knowledge.name}")

    # Determine which platforms to retry
    if platform_names:
        retry_platforms = list(platform_names)
    else:
        retry_platforms = campaign_obj.failed_platforms

    if not retry_platforms:
        console.print("  No failed platforms to retry.")
        return

    console.print(f"  Retrying: {', '.join(retry_platforms)}")

    # Load config and engine
    config_path = ctx.obj.get("config_path")
    config = load_config(config_path)
    llm = create_provider(config.llm)

    store = EncryptedCredentialStore(
        key_path=get_master_key_path(),
        cred_path=get_credentials_path(),
    )
    resolver = CredentialResolver(store)
    engine = ContentEngine(config=config, llm_provider=llm, credential_resolver=resolver)

    # Regenerate content if requested
    if regenerate:
        console.print("  Regenerating content...")
        platforms_config = engine.get_enabled_platforms(retry_platforms)
        new_contents = await engine.generate_content(
            topic=campaign_obj.topic_knowledge,
            platforms=platforms_config,
            canonical_url=campaign_obj.canonical_url,
        )
        campaign_obj.contents.update(new_contents)
    else:
        console.print("  Using saved content (regenerate with --regenerate)")

    # Get contents for retry platforms
    retry_contents = {
        p: campaign_obj.contents[p]
        for p in retry_platforms
        if p in campaign_obj.contents
    }

    if not retry_contents:
        print_error("No content available for retry platforms.")
        return

    # Publish
    console.print(f"\n[bold]Publishing {len(retry_contents)} platforms...[/bold]")

    platforms_config = engine.get_enabled_platforms(retry_platforms)
    results = await engine.publish_content(retry_contents, platforms_config)

    # Update campaign
    for result in results:
        campaign_obj.results[result.platform_name] = result

    campaign_obj.update_status()
    manager.update(campaign_obj)

    # Show results
    results_table = format_results_table(results)
    console.print(results_table)

    success_count = campaign_obj.success_count
    total = campaign_obj.total_platforms
    console.print(f"\nCampaign {campaign_id} updated: {success_count}/{total} platforms successful")

    still_failing = campaign_obj.failed_platforms
    if still_failing:
        console.print(f"  Still failing: {', '.join(still_failing)}")
