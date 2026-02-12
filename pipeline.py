"""Orchestrator — chains Research → Scriptwriter → Editor into a single pipeline."""

import json
import os
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from agents.research import ResearchAgent
from agents.scriptwriter import ScriptwriterAgent
from agents.editor import EditorAgent
from config import settings

console = Console()


def run_pipeline(
    category: str | None = None,
    topics: list[str] | None = None,
    topic_count: int = 3,
    script_variations: int | None = None,
    max_edit_passes: int | None = None,
    output_dir: str = "output",
) -> Path:
    """
    Run the full Research → Scriptwriter → Editor pipeline.

    Args:
        category: Topic category filter (ai, tech, startups, all).
        topics: Explicit topic list. If provided, skips discovery.
        topic_count: Number of topics to discover (ignored if topics provided).
        script_variations: Number of script variations per topic.
        max_edit_passes: Max editing passes per script.
        output_dir: Directory to save results.

    Returns:
        Path to the output directory for this run.
    """
    cat = category or settings.category
    variations = script_variations or settings.script_variations
    passes = max_edit_passes or settings.max_edit_passes

    console.print(
        Panel(
            f"[bold]Category:[/] {cat}\n"
            f"[bold]Topics:[/] {len(topics) if topics else f'{topic_count} (auto-discover)'}\n"
            f"[bold]Script variations:[/] {variations}\n"
            f"[bold]Edit passes:[/] {passes}",
            title="🎬 Content Agent Pipeline",
            border_style="bright_blue",
        )
    )

    # ── Stage 1: Research ─────────────────────────────────────────────
    console.rule("[bold blue]Stage 1: Research")
    research_agent = ResearchAgent()

    if topics:
        # User provided explicit topics — research each one directly
        briefs = []
        for t in topics:
            research = research_agent.deep_research(topic=t, hook_angle="curiosity")
            from agents.research import TopicBrief
            briefs.append(
                TopicBrief(title=t, category=cat, hook_angle="curiosity", research=research)
            )
    else:
        briefs = research_agent.run(category=cat, count=topic_count)

    console.print(f"\n[bold green]✓ Research complete:[/] {len(briefs)} topics\n")

    # ── Stage 2: Scriptwriting ────────────────────────────────────────
    console.rule("[bold magenta]Stage 2: Scriptwriting")
    scriptwriter = ScriptwriterAgent()

    topics_with_research = [
        {"topic": b.title, "research": b.research} for b in briefs
    ]
    script_bundles = scriptwriter.run(
        topics_with_research=topics_with_research,
        variations=variations,
    )

    total_scripts = sum(len(b.scripts) for b in script_bundles)
    console.print(
        f"\n[bold green]✓ Scriptwriting complete:[/] {total_scripts} scripts\n"
    )

    # ── Stage 3: Editing ──────────────────────────────────────────────
    console.rule("[bold yellow]Stage 3: Editing")
    editor = EditorAgent()

    editor_input = [
        {"topic": b.topic, "scripts": b.scripts} for b in script_bundles
    ]
    edited_bundles = editor.run(script_bundles=editor_input, max_passes=passes)

    total_edits = sum(len(b.edits) for b in edited_bundles)
    console.print(f"\n[bold green]✓ Editing complete:[/] {total_edits} scripts polished\n")

    # ── Save Output ───────────────────────────────────────────────────
    console.rule("[bold green]Saving Results")
    run_dir = _save_results(output_dir, briefs, script_bundles, edited_bundles)

    console.print(
        Panel(
            f"[bold green]Pipeline complete![/]\n\n"
            f"  Topics researched: {len(briefs)}\n"
            f"  Scripts written:   {total_scripts}\n"
            f"  Scripts edited:    {total_edits}\n\n"
            f"  Output saved to:   [bold]{run_dir}[/]",
            title="✅ Done",
            border_style="green",
        )
    )

    return run_dir


def _save_results(output_dir, briefs, script_bundles, edited_bundles) -> Path:
    """Save all pipeline output to timestamped directory."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path(output_dir) / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)

    # Save research briefs
    research_dir = run_dir / "research"
    research_dir.mkdir(exist_ok=True)
    for i, brief in enumerate(briefs):
        slug = _slugify(brief.title)
        with open(research_dir / f"{i+1}_{slug}.md", "w") as f:
            f.write(f"# {brief.title}\n\n")
            f.write(f"**Category:** {brief.category}\n")
            f.write(f"**Hook Angle:** {brief.hook_angle}\n\n")
            f.write("## Research Brief\n\n")
            f.write(brief.research)

    # Save raw scripts
    scripts_dir = run_dir / "scripts_draft"
    scripts_dir.mkdir(exist_ok=True)
    for i, bundle in enumerate(script_bundles):
        slug = _slugify(bundle.topic)
        with open(scripts_dir / f"{i+1}_{slug}.md", "w") as f:
            f.write(f"# Scripts: {bundle.topic}\n\n")
            f.write(bundle.raw_scripts)

    # Save final edited scripts
    final_dir = run_dir / "scripts_final"
    final_dir.mkdir(exist_ok=True)
    for i, bundle in enumerate(edited_bundles):
        slug = _slugify(bundle.topic)
        topic_dir = final_dir / f"{i+1}_{slug}"
        topic_dir.mkdir(exist_ok=True)

        for j, edit in enumerate(bundle.edits):
            with open(topic_dir / f"{edit.duration}.md", "w") as f:
                f.write(f"# {bundle.topic} — {edit.duration} Reel\n\n")
                f.write(f"**Editing passes:** {edit.passes}\n")
                f.write(f"**Approved:** {'Yes' if edit.approved else 'No (max passes reached)'}\n")
                if edit.scores:
                    last = edit.scores[-1]
                    f.write(
                        f"**Final scores:** Hook={last.get('hook', '?')}/10, "
                        f"Clarity={last.get('clarity', '?')}/10, "
                        f"Conversational={last.get('conversational', '?')}/10\n"
                    )
                f.write("\n---\n\n")
                f.write(edit.final_script)

    # Save structured JSON for programmatic access
    summary = {
        "timestamp": timestamp,
        "topics": [
            {
                "title": b.title,
                "category": b.category,
                "hook_angle": b.hook_angle,
                "scripts": [
                    {
                        "duration": e.duration,
                        "approved": e.approved,
                        "passes": e.passes,
                        "scores": e.scores,
                    }
                    for e in eb.edits
                ],
            }
            for b, eb in zip(briefs, edited_bundles)
        ],
    }
    with open(run_dir / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    console.print(f"[dim]Saved to {run_dir}[/]")
    return run_dir


def _slugify(text: str) -> str:
    """Convert text to a filesystem-safe slug."""
    import re
    slug = re.sub(r"[^\w\s-]", "", text.lower())
    slug = re.sub(r"[\s_]+", "_", slug)
    return slug[:60].strip("_")
