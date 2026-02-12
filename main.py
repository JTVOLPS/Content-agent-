#!/usr/bin/env python3
"""CLI entry point for the Content Agent pipeline."""

import click
from rich.console import Console

from pipeline import run_pipeline

console = Console()


@click.group()
def cli():
    """Content Agent — AI-powered reel script generator."""
    pass


@cli.command()
@click.option(
    "--category",
    type=click.Choice(["ai", "tech", "startups", "all"]),
    default="all",
    help="Topic category to focus on.",
)
@click.option("--topics", type=str, default=None, help="Comma-separated list of topics (skips auto-discovery).")
@click.option("--count", type=int, default=3, help="Number of topics to discover.")
@click.option("--variations", type=int, default=3, help="Number of script variations per topic.")
@click.option("--edit-passes", type=int, default=2, help="Max editing passes per script.")
@click.option("--output", type=str, default="output", help="Output directory.")
def run(category, topics, count, variations, edit_passes, output):
    """Run the full Research → Scriptwriter → Editor pipeline."""
    topic_list = None
    if topics:
        topic_list = [t.strip() for t in topics.split(",") if t.strip()]

    run_pipeline(
        category=category,
        topics=topic_list,
        topic_count=count,
        script_variations=variations,
        max_edit_passes=edit_passes,
        output_dir=output,
    )


@cli.command()
@click.option(
    "--category",
    type=click.Choice(["ai", "tech", "startups", "all"]),
    default="all",
    help="Topic category to focus on.",
)
@click.option("--count", type=int, default=5, help="Number of topics to discover.")
def discover(category, count):
    """Discover trending topics without writing scripts."""
    from agents.research import ResearchAgent

    agent = ResearchAgent()
    result = agent.discover_topics(category=category, count=count)
    console.print("\n")
    console.print(result)


@cli.command()
@click.argument("topic")
@click.option("--variations", type=int, default=3, help="Number of script variations.")
@click.option("--edit-passes", type=int, default=2, help="Max editing passes per script.")
@click.option("--output", type=str, default="output", help="Output directory.")
def single(topic, variations, edit_passes, output):
    """Run the pipeline for a single specific topic."""
    run_pipeline(
        topics=[topic],
        script_variations=variations,
        max_edit_passes=edit_passes,
        output_dir=output,
    )


if __name__ == "__main__":
    cli()
