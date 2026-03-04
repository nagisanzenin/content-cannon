"""The main 'fire' command: topic -> generate -> publish."""

import asyncio
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from content_cannon.cli.formatters import (
    console,
    format_preview_panel,
    format_results_table,
    print_error,
    print_info,
    print_success,
)

from content_cannon.constants import EXIT_FULL_FAILURE, EXIT_PARTIAL_FAILURE, EXIT_SUCCESS


@click.command()
@click.argument("topic")
@click.option("--platforms", "platform_list", default=None, help="Comma-separated platform list")
@click.option("--dry-run", is_flag=True, default=False, help="Generate and preview without publishing")
@click.option("--confirm/--no-confirm", default=True, help="Prompt for confirmation before publishing")
@click.option("--canonical-url", default=None, help="Set canonical URL for cross-posted content")
@click.option("--campaign-name", default=None, help="Name for this campaign")
@click.option("--llm-provider", default=None, help="Override LLM provider [claude|ollama]")
@click.option("--temperature", type=float, default=None, help="Override LLM temperature")
@click.option("--headed", is_flag=True, default=False, help="Run browser adapters in headed mode")
@click.pass_context
def fire(
    ctx: click.Context,
    topic: str,
    platform_list: Optional[str],
    dry_run: bool,
    confirm: bool,
    canonical_url: Optional[str],
    campaign_name: Optional[str],
    llm_provider: Optional[str],
    temperature: Optional[float],
    headed: bool,
) -> None:
    """Generate and publish content across platforms.

    TOPIC can be a URL, file path, or free text description.
    """
    asyncio.run(_fire_async(
        ctx=ctx,
        topic=topic,
        platform_list=platform_list,
        dry_run=dry_run,
        confirm=confirm,
        canonical_url=canonical_url,
        campaign_name=campaign_name,
        llm_provider=llm_provider,
        temperature=temperature,
        headed=headed,
    ))


async def _fire_async(
    ctx: click.Context,
    topic: str,
    platform_list: Optional[str],
    dry_run: bool,
    confirm: bool,
    canonical_url: Optional[str],
    campaign_name: Optional[str],
    llm_provider: Optional[str],
    temperature: Optional[float],
    headed: bool,
) -> None:
    """Async implementation of the fire command."""
    from content_cannon.auth.resolver import CredentialResolver
    from content_cannon.auth.store import EncryptedCredentialStore
    from content_cannon.campaigns.manager import CampaignManager
    from content_cannon.config.loader import load_config
    from content_cannon.config.paths import get_credentials_path, get_master_key_path
    from content_cannon.core.engine import ContentEngine
    from content_cannon.llm.factory import create_provider

    # Load config
    config_path = ctx.obj.get("config_path")
    config = load_config(config_path)

    # Apply overrides
    if llm_provider:
        config.llm.provider = llm_provider
    if temperature is not None:
        config.llm.temperature = temperature
    if headed:
        config.publishing.headed_browser = True

    # Create LLM provider
    llm = create_provider(config.llm)

    # Create credential resolver
    store = EncryptedCredentialStore(
        key_path=get_master_key_path(),
        cred_path=get_credentials_path(),
    )
    resolver = CredentialResolver(store)

    # Create engine
    engine = ContentEngine(config=config, llm_provider=llm, credential_resolver=resolver)

    # Parse platform filter
    platform_filter = None
    if platform_list:
        platform_filter = [p.strip() for p in platform_list.split(",")]

    quiet = ctx.obj.get("quiet", False)

    # Step 1: Parse topic
    if not quiet:
        console.print("\n[bold]Parsing topic...[/bold]")

    topic_knowledge = await engine.parse_topic(topic)

    if not quiet:
        console.print(f"  Source: {topic_knowledge.input_type.value}")
        console.print(f"  Extracted: {len(topic_knowledge.key_facts)} facts, "
                      f"{len(topic_knowledge.features)} features, "
                      f"{len(topic_knowledge.value_propositions)} value propositions")

    # Step 2: Get target platforms
    platforms = engine.get_enabled_platforms(platform_filter)
    if not platforms:
        print_error("No enabled platforms found. Enable platforms in config.yaml.")
        ctx.exit(EXIT_FULL_FAILURE)
        return

    # Step 3: Generate content
    if not quiet:
        console.print(f"\n[bold]Generating content for {len(platforms)} platforms...[/bold]")

    contents = await engine.generate_content(
        topic=topic_knowledge,
        platforms=platforms,
        canonical_url=canonical_url or config.default_canonical_url,
    )

    # Step 4: Show preview
    if not quiet:
        console.print()
        from content_cannon.adapters.registry import AdapterRegistry

        for platform_name, content in contents.items():
            try:
                adapter_cls = AdapterRegistry.get(platform_name)
                adapter = adapter_cls()
                preview_text = adapter.preview(content)
                display_name = getattr(adapter, "display_name", platform_name)
            except Exception:
                preview_text = f"Title: {content.title}\n{content.body[:300]}"
                display_name = platform_name

            panel = format_preview_panel(
                platform_name=platform_name,
                display_name=display_name,
                content=content,
                preview_text=preview_text,
            )
            console.print(panel)

    # Step 5: Dry run stop
    if dry_run:
        if not quiet:
            console.print("\n[bold yellow]Dry run[/bold yellow] - content generated but not published.")

        # Save campaign as draft
        from content_cannon.models.campaign import Campaign, CampaignStatus
        import hashlib, time
        campaign_id = hashlib.sha256(f"{topic}{time.time()}".encode()).hexdigest()[:6]
        campaign_obj = Campaign(
            campaign_id=campaign_id,
            name=campaign_name,
            topic_knowledge=topic_knowledge,
            contents=contents,
            platforms_targeted=list(platforms.keys()),
            llm_provider=llm.provider_name,
            llm_model=llm.get_model_name(),
            canonical_url=canonical_url,
            dry_run=True,
            status=CampaignStatus.DRAFT,
        )

        if config.publishing.save_campaigns:
            manager = CampaignManager()
            saved_path = manager.save(campaign_obj)
            if not quiet:
                console.print(f"Campaign saved: {campaign_id}")

        return

    # Step 6: Confirm
    if confirm and not quiet:
        proceed = click.confirm(
            f"\nPublish to {len(platforms)} platforms?",
            default=False,
        )
        if not proceed:
            console.print("Aborted.")
            return

    # Step 7: Publish
    if not quiet:
        console.print("\n[bold]Publishing...[/bold]")

    results = await engine.publish_content(contents, platforms)

    # Step 8: Show results
    if not quiet:
        results_table = format_results_table(results)
        console.print(results_table)

    # Step 9: Save campaign
    from content_cannon.models.campaign import Campaign, CampaignStatus
    import hashlib, time
    from datetime import datetime, timezone

    campaign_id = hashlib.sha256(f"{topic}{time.time()}".encode()).hexdigest()[:6]
    campaign_obj = Campaign(
        campaign_id=campaign_id,
        name=campaign_name,
        topic_knowledge=topic_knowledge,
        contents=contents,
        results={r.platform_name: r for r in results},
        platforms_targeted=list(platforms.keys()),
        llm_provider=llm.provider_name,
        llm_model=llm.get_model_name(),
        canonical_url=canonical_url,
        published_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )
    campaign_obj.update_status()

    if config.publishing.save_campaigns:
        manager = CampaignManager()
        manager.save(campaign_obj)
        if not quiet:
            console.print(f"\nCampaign saved: {campaign_id}")

    # Exit code
    success_count = sum(1 for r in results if r.success)
    if success_count == len(results):
        ctx.exit(EXIT_SUCCESS)
    elif success_count > 0:
        if not quiet:
            failed = [r.platform_name for r in results if not r.success]
            console.print(f"\n[yellow]{len(failed)} of {len(results)} platforms failed.[/yellow]")
            console.print(f"  To retry: content-cannon campaign retry {campaign_id}")
        ctx.exit(EXIT_PARTIAL_FAILURE)
    else:
        ctx.exit(EXIT_FULL_FAILURE)
