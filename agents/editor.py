"""Editor Agent — iterates scripts for clarity, conversational tone, and viral hooks."""

from dataclasses import dataclass, field
from rich.console import Console

from llm import call_llm
from prompts.editor import EDITOR_SYSTEM, EDITOR_USER, EDITOR_FINAL_PASS_USER

console = Console()


@dataclass
class EditResult:
    duration: str
    topic: str
    original_script: str
    final_script: str
    scores: list[dict]
    passes: int
    approved: bool


@dataclass
class EditedBundle:
    topic: str
    edits: list[EditResult] = field(default_factory=list)


class EditorAgent:
    """Iterates on scripts for clarity, conversational tone, and viral hook power."""

    def edit_script(
        self,
        topic: str,
        script: str,
        duration: str,
        max_passes: int = 2,
    ) -> EditResult:
        """Run editing passes on a single script until approved or max passes hit."""
        console.print(
            f"[bold yellow]📝 Editor Agent:[/] Editing {duration} script for: {topic}"
        )

        current_script = script
        all_scores: list[dict] = []
        approved = False

        for pass_num in range(1, max_passes + 1):
            console.print(f"  [dim]Pass {pass_num}/{max_passes}...[/]")

            if pass_num == 1:
                user_prompt = EDITOR_USER.format(
                    duration=duration,
                    topic=topic,
                    script=current_script,
                )
            else:
                scores_summary = "\n".join(
                    f"  Pass {i+1}: Hook={s.get('hook', '?')}, "
                    f"Clarity={s.get('clarity', '?')}, "
                    f"Conversational={s.get('conversational', '?')}"
                    for i, s in enumerate(all_scores)
                )
                user_prompt = EDITOR_FINAL_PASS_USER.format(
                    pass_number=pass_num,
                    duration=duration,
                    topic=topic,
                    previous_scores=scores_summary,
                    script=current_script,
                )

            response = call_llm(EDITOR_SYSTEM, user_prompt, temperature=0.6)

            # Check if the editor approved without changes
            if response.strip().startswith("APPROVED"):
                approved = True
                # Extract final script after "APPROVED" line
                lines = response.split("\n", 1)
                if len(lines) > 1:
                    current_script = lines[1].strip()
                console.print(f"  [green]✓ Approved on pass {pass_num}[/]")
                break

            # Parse scores from the response
            scores = self._parse_scores(response)
            all_scores.append(scores)

            # Extract the edited script from the response
            edited = self._extract_edited_script(response)
            if edited:
                current_script = edited

        if not approved:
            console.print(
                f"  [yellow]→ Max passes reached, using best version[/]"
            )

        console.print(f"[green]✓[/] Editing complete for {duration} — {topic}\n")

        return EditResult(
            duration=duration,
            topic=topic,
            original_script=script,
            final_script=current_script,
            scores=all_scores,
            passes=pass_num if approved else max_passes,
            approved=approved,
        )

    def _parse_scores(self, response: str) -> dict:
        """Extract hook, clarity, and conversational scores from editor response."""
        scores: dict = {}
        for line in response.split("\n"):
            lower = line.lower()
            if "hook score" in lower:
                scores["hook"] = self._extract_number(line)
            elif "clarity score" in lower:
                scores["clarity"] = self._extract_number(line)
            elif "conversational score" in lower:
                scores["conversational"] = self._extract_number(line)
        return scores

    def _extract_number(self, text: str) -> int:
        """Pull the first number from a line like 'HOOK SCORE (7/10)'."""
        import re
        match = re.search(r"(\d+)\s*/?\s*10", text)
        if match:
            return int(match.group(1))
        match = re.search(r"\((\d+)\)", text)
        if match:
            return int(match.group(1))
        return 0

    def _extract_edited_script(self, response: str) -> str | None:
        """Extract the edited script section from the editor's response."""
        markers = ["**EDITED SCRIPT**", "## EDITED SCRIPT", "EDITED SCRIPT:"]
        lower_resp = response.lower()

        for marker in markers:
            idx = lower_resp.find(marker.lower())
            if idx != -1:
                after = response[idx + len(marker):]
                # Find the next section header (CHANGE LOG) and cut before it
                end_markers = ["**CHANGE LOG**", "## CHANGE LOG", "CHANGE LOG:"]
                end_idx = len(after)
                for em in end_markers:
                    ei = after.lower().find(em.lower())
                    if ei != -1 and ei < end_idx:
                        end_idx = ei
                return after[:end_idx].strip().strip(":")

        return None

    def run(
        self,
        script_bundles: list[dict],
        max_passes: int = 2,
    ) -> list[EditedBundle]:
        """Edit all scripts across all topic bundles."""
        edited_bundles: list[EditedBundle] = []

        for bundle in script_bundles:
            topic = bundle["topic"]
            edited_bundle = EditedBundle(topic=topic)

            for script_data in bundle["scripts"]:
                result = self.edit_script(
                    topic=topic,
                    script=script_data["body"],
                    duration=script_data.get("duration", "unknown"),
                    max_passes=max_passes,
                )
                edited_bundle.edits.append(result)

            edited_bundles.append(edited_bundle)

        return edited_bundles
