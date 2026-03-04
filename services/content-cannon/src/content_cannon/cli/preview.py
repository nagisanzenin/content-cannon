"""Preview command: generate and display content for a single platform."""

import asyncio
import json
from typing import Optional

import click
from rich.console import Console

from content_cannon.cli.formatters import format_preview_panel


console = Console()


@click.command()
@click.argument("topic")
@click.option("--platform", default="reddit", help="Platform to preview [default: reddit]")
@click.option(
    "--format", "output_format",
    type=click.Choice(["rich", "plain", "json", "markdown"]),
    default="rich",
    help="Output format",
)
@click.option("--llm-provider", default=None, help="Override LLM provider")
@click.pass_context
def preview(
    ctx: click.Context,
    topic: str,
    platform: str,
    output_format: str,
    llm_provider: Optional[str],
) -> None:
    """Generate and preview content for a specific platform.

    TOPIC can be a URL, file path, or free text description.
    """
    asyncio.run(_preview_async(
        ctx=ctx,
        topic=topic,
        platform=platform,
        output_format=output_format,
        llm_provider=llm_provider,
    ))


async def _preview_async(
    ctx: click.Context,
    topic: str,
    platform: str,
    output_format: str,
    llm_provider: Optional[str],
) -> None:
    """Async implementation of the preview command."""
    from content_cannon.config.loader import load_config
    from content_cannon.core.content_generator import ContentGenerator
    from content_cannon.core.topic_parser import TopicParser
    from content_cannon.llm.factory import create_provider
    from content_cannon.models.platform_config import PlatformConfig

    # Load config
    config_path = ctx.obj.get("config_path")
    config = load_config(config_path)

    if llm_provider:
        config.llm.provider = llm_provider

    # Create LLM provider
    llm = create_provider(config.llm)

    # Parse topic
    parser = TopicParser(llm)
    topic_knowledge = await parser.parse(topic)

    # Get platform config
    platform_config = config.platforms.get(platform, PlatformConfig(enabled=True))

    # Generate content
    generator = ContentGenerator(llm)
    content = await generator.generate_content(
        topic=topic_knowledge,
        platform_name=platform,
        platform_config=platform_config,
    )

    # Format output
    if output_format == "json":
        data = {
            "platform": content.platform_name,
            "title": content.title,
            "body": content.body,
            "tags": content.tags,
            "canonical_url": str(content.canonical_url) if content.canonical_url else None,
            "char_count": content.char_count,
            "estimated_read_time": f"{content.estimated_read_time_minutes} min"
            if content.estimated_read_time_minutes else None,
        }
        click.echo(json.dumps(data, indent=2))

    elif output_format == "plain":
        if content.title:
            click.echo(f"Title: {content.title}")
            click.echo()
        click.echo(content.body)
        if content.tags:
            click.echo(f"\nTags: {', '.join(content.tags)}")

    elif output_format == "markdown":
        if content.title:
            click.echo(f"# {content.title}")
            click.echo()
        click.echo(content.body)
        if content.tags:
            click.echo(f"\n---\nTags: {', '.join(content.tags)}")

    else:  # rich
        try:
            from content_cannon.adapters.registry import AdapterRegistry
            adapter_cls = AdapterRegistry.get(platform)
            adapter = adapter_cls()
            preview_text = adapter.preview(content)
            display_name = getattr(adapter, "display_name", platform)
        except Exception:
            preview_text = f"Title: {content.title}\n\n{content.body}"
            display_name = platform

        panel = format_preview_panel(
            platform_name=platform,
            display_name=display_name,
            content=content,
            preview_text=preview_text,
        )
        console.print()
        console.print(panel)
