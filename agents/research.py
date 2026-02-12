"""Research Agent — discovers trending topics and produces deep research briefs."""

from dataclasses import dataclass
from rich.console import Console

from llm import call_llm
from prompts.research import (
    TOPIC_DISCOVERY_SYSTEM,
    TOPIC_DISCOVERY_USER,
    DEEP_RESEARCH_SYSTEM,
    DEEP_RESEARCH_USER,
)

console = Console()


@dataclass
class TopicBrief:
    title: str
    category: str
    hook_angle: str
    research: str


class ResearchAgent:
    """Discovers trending topics and researches them for scriptwriting."""

    def discover_topics(self, category: str = "all", count: int = 5) -> str:
        """Find trending topics in AI, Tech, and Startups."""
        console.print("[bold blue]🔍 Research Agent:[/] Discovering trending topics...")
        user_prompt = TOPIC_DISCOVERY_USER.format(category=category, count=count)
        result = call_llm(TOPIC_DISCOVERY_SYSTEM, user_prompt, temperature=0.9)
        console.print(f"[green]✓[/] Found {count} topic ideas\n")
        return result

    def deep_research(self, topic: str, hook_angle: str) -> str:
        """Produce a detailed research brief for a single topic."""
        console.print(f"[bold blue]📚 Research Agent:[/] Deep-diving into: {topic}")
        user_prompt = DEEP_RESEARCH_USER.format(topic=topic, hook_angle=hook_angle)
        result = call_llm(DEEP_RESEARCH_SYSTEM, user_prompt, temperature=0.5)
        console.print(f"[green]✓[/] Research brief complete for: {topic}\n")
        return result

    def run(self, category: str = "all", count: int = 3) -> list[TopicBrief]:
        """Full pipeline: discover topics, then research each one."""
        raw_topics = self.discover_topics(category=category, count=count)

        # Parse topics from the LLM response — ask LLM to structure them
        parsed = call_llm(
            system_prompt=(
                "Extract the topics from the text below. Return ONLY a Python-parseable "
                "list of dicts, each with keys: title, category, hook_angle. "
                "No markdown fences, no explanation — just the raw Python list."
            ),
            user_prompt=raw_topics,
            temperature=0.0,
        )

        try:
            import ast
            topics = ast.literal_eval(parsed.strip())
        except (ValueError, SyntaxError):
            # Fallback: treat the whole response as a single topic
            console.print("[yellow]⚠ Could not parse topics, using raw response[/]")
            topics = [
                {
                    "title": "AI Trends This Week",
                    "category": category,
                    "hook_angle": "curiosity",
                }
            ]

        briefs: list[TopicBrief] = []
        for t in topics[:count]:
            research = self.deep_research(
                topic=t["title"],
                hook_angle=t.get("hook_angle", "curiosity"),
            )
            briefs.append(
                TopicBrief(
                    title=t["title"],
                    category=t.get("category", category),
                    hook_angle=t.get("hook_angle", ""),
                    research=research,
                )
            )

        return briefs
