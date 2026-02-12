"""Flask web frontend for the Content Agent pipeline."""

import json
import threading
import uuid
from pathlib import Path

from flask import Flask, render_template, request, jsonify

from agents.research import ResearchAgent, TopicBrief
from agents.scriptwriter import ScriptwriterAgent
from agents.editor import EditorAgent

app = Flask(__name__)

# In-memory store for running jobs
jobs: dict[str, dict] = {}


@app.route("/")
def index():
    """Serve the main UI."""
    return render_template("index.html")


@app.route("/api/run", methods=["POST"])
def api_run():
    """Start a pipeline run. Returns a job ID for polling progress."""
    data = request.get_json()
    topic = data.get("topic", "").strip()
    category = data.get("category", "all")
    num_scripts = int(data.get("num_scripts", 3))
    durations = data.get("durations", ["30s", "60s", "2min"])
    edit_passes = int(data.get("edit_passes", 2))

    if not topic and category == "all":
        # Auto-discover mode
        pass

    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "status": "running",
        "stage": "Starting...",
        "progress": 0,
        "results": None,
        "error": None,
    }

    thread = threading.Thread(
        target=_run_pipeline_job,
        args=(job_id, topic, category, num_scripts, durations, edit_passes),
        daemon=True,
    )
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/api/status/<job_id>")
def api_status(job_id):
    """Poll job progress."""
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)


@app.route("/api/history")
def api_history():
    """List previous runs from the output directory."""
    output_dir = Path("output")
    if not output_dir.exists():
        return jsonify([])

    runs = []
    for run_dir in sorted(output_dir.iterdir(), reverse=True):
        if run_dir.is_dir():
            summary_path = run_dir / "summary.json"
            if summary_path.exists():
                with open(summary_path) as f:
                    summary = json.load(f)
                runs.append(summary)
    return jsonify(runs[:20])


def _run_pipeline_job(job_id, topic, category, num_scripts, durations, edit_passes):
    """Execute the pipeline in a background thread."""
    try:
        job = jobs[job_id]

        # Stage 1: Research
        job["stage"] = "Researching topic..."
        job["progress"] = 10
        research_agent = ResearchAgent()

        if topic:
            research = research_agent.deep_research(topic=topic, hook_angle="curiosity")
            briefs = [
                TopicBrief(
                    title=topic,
                    category=category,
                    hook_angle="curiosity",
                    research=research,
                )
            ]
        else:
            briefs = research_agent.run(category=category, count=1)

        job["stage"] = "Research complete"
        job["progress"] = 30

        # Stage 2: Scriptwriting
        job["stage"] = "Writing scripts..."
        job["progress"] = 40
        scriptwriter = ScriptwriterAgent()

        topics_with_research = [
            {"topic": b.title, "research": b.research} for b in briefs
        ]
        script_bundles = scriptwriter.run(
            topics_with_research=topics_with_research,
            variations=num_scripts,
        )

        job["stage"] = "Scripts written"
        job["progress"] = 60

        # Stage 3: Editing — filter scripts to only requested durations
        job["stage"] = "Editing & polishing scripts..."
        job["progress"] = 70
        editor = EditorAgent()

        editor_input = []
        for bundle in script_bundles:
            filtered_scripts = [
                s for s in bundle.scripts
                if s.get("duration") in durations
            ]
            # If filtering removed everything, keep all
            if not filtered_scripts:
                filtered_scripts = bundle.scripts
            editor_input.append({"topic": bundle.topic, "scripts": filtered_scripts})

        edited_bundles = editor.run(script_bundles=editor_input, max_passes=edit_passes)

        job["stage"] = "Saving results..."
        job["progress"] = 90

        # Save output
        from pipeline import _save_results
        run_dir = _save_results("output", briefs, script_bundles, edited_bundles)

        # Build results for the frontend
        results = {
            "topic": briefs[0].title,
            "category": briefs[0].category,
            "hook_angle": briefs[0].hook_angle,
            "scripts": [],
        }

        for bundle in edited_bundles:
            for edit in bundle.edits:
                scores = edit.scores[-1] if edit.scores else {}
                results["scripts"].append({
                    "duration": edit.duration,
                    "content": edit.final_script,
                    "approved": edit.approved,
                    "passes": edit.passes,
                    "scores": {
                        "hook": scores.get("hook", 0),
                        "clarity": scores.get("clarity", 0),
                        "conversational": scores.get("conversational", 0),
                    },
                })

        job["status"] = "complete"
        job["stage"] = "Done!"
        job["progress"] = 100
        job["results"] = results

    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["stage"] = "Error"
        jobs[job_id]["error"] = str(e)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
