"""Scriptwriter Agent — turns research briefs into reel scripts of varying lengths."""

from dataclasses import dataclass
from rich.console import Console

from llm import call_llm
from prompts.scriptwriter import (
    SCRIPTWRITER_SYSTEM,
    SCRIPTWRITER_USER,
    EXTRA_VARIATION_TEMPLATE,
)

console = Console()


@dataclass
class ScriptBundle:
    topic: str
    raw_scripts: str  # Full LLM output containing all script variations
    scripts: list[dict]  # Parsed individual scripts


class ScriptwriterAgent:
    """Converts research briefs into short-form video scripts."""

    def write_scripts(
        self,
        topic: str,
        research: str,
        variations: int = 3,
    ) -> ScriptBundle:
        """Generate script variations for a single topic."""
        console.print(
            f"[bold magenta]✍️  Scriptwriter Agent:[/] Writing scripts for: {topic}"
        )

        # Build extra variation instructions beyond the base 3
        extra = ""
        if variations > 3:
            durations = [("30-second", 75), ("60-second", 150), ("2-minute", 300)]
            for i in range(variations - 3):
                dur, words = durations[i % len(durations)]
                extra += EXTRA_VARIATION_TEMPLATE.format(
                    n=4 + i, duration=dur, words=words
                )

        user_prompt = SCRIPTWRITER_USER.format(
            count=variations,
            topic=topic,
            research=research,
            extra_variations=extra,
        )

        raw = call_llm(SCRIPTWRITER_SYSTEM, user_prompt, temperature=0.8)

        # Parse individual scripts from the response
        scripts = self._parse_scripts(raw)
        console.print(
            f"[green]✓[/] Generated {len(scripts)} script(s) for: {topic}\n"
        )

        return ScriptBundle(topic=topic, raw_scripts=raw, scripts=scripts)

    def _parse_scripts(self, raw: str) -> list[dict]:
        """Split the LLM response into individual script dicts."""
        scripts = []
        current: dict | None = None

        for line in raw.split("\n"):
            lower = line.lower().strip()
            # Detect script boundaries by duration labels
            if any(
                tag in lower
                for tag in ["30-second", "60-second", "2-minute", "alternate angle"]
            ):
                if current and current.get("body"):
                    scripts.append(current)
                # Determine duration
                if "30" in lower:
                    duration = "30s"
                elif "60" in lower:
                    duration = "60s"
                elif "2-min" in lower or "2 min" in lower:
                    duration = "2min"
                else:
                    duration = "variant"
                current = {"duration": duration, "header": line.strip(), "body": ""}
            elif current is not None:
                current["body"] += line + "\n"

        if current and current.get("body"):
            scripts.append(current)

        # Fallback if parsing failed
        if not scripts:
            scripts = [{"duration": "full", "header": "Complete Scripts", "body": raw}]

        return scripts

    def run(
        self,
        topics_with_research: list[dict],
        variations: int = 3,
    ) -> list[ScriptBundle]:
        """Write scripts for multiple researched topics."""
        bundles: list[ScriptBundle] = []
        for item in topics_with_research:
            bundle = self.write_scripts(
                topic=item["topic"],
                research=item["research"],
                variations=variations,
            )
            bundles.append(bundle)
        return bundles
