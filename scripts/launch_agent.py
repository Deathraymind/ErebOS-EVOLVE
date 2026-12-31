import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
GROUND_TRUTH = ROOT / "knowledge/ground_truth/linux_history.json"
COMPARATOR = ROOT / "scripts/compare_ground_truth.py"


def launch_agent(name, model, instructions, task, timeout=1800, extra_files=None):
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    output_dir = RUNS / f"{name}-{timestamp}"
    output_dir.mkdir(parents=True)

    file_context = ""
    for label, path in (extra_files or {}).items():
        file_context += f"\n\n--- {label} ---\n{path.read_text(encoding='utf-8')}"

    prompt = f"""
    Follow these agent instructions:

    {instructions.read_text(encoding="utf-8")}

    Your assigned task:

    {task}
    {file_context}
    """

    command = ["opencode", "run", "--model", model, prompt]

    print(f"Launching {name}...")

    result = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, timeout=timeout
    )
    (output_dir / "output.txt").write_text(result.stdout, encoding="utf-8")
    (output_dir / "stderr.txt").write_text(result.stderr, encoding="utf-8")

    if result.returncode != 0:
        raise RuntimeError(
            f"{name} failed with exit code {result.returncode}; "
            f"see {output_dir / 'stderr.txt'}"
        )

    print(f"{name} finished.")
    print("Exit code:", result.returncode)
    print("Saved to:", output_dir)
    return output_dir


def run_ground_truth_comparison(report_path, output_path):
    """Run deterministic comparison; preserve the experiment if its ledger is absent."""
    result = subprocess.run(
        [
            sys.executable,
            str(COMPARATOR),
            "--report",
            str(report_path),
            "--dataset",
            str(GROUND_TRUTH),
            "--output",
            str(output_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        return json.loads(output_path.read_text(encoding="utf-8"))

    error_text = (result.stderr or result.stdout).strip()
    fallback = {
        "comparison_type": "not_performed",
        "status": "LEDGER_MISSING_OR_INVALID",
        "semantic_verification_performed": False,
        "reason": error_text,
        "warning": (
            "The Researcher report was preserved, but no usable structured claim "
            "ledger was found. No deterministic comparison was performed. The "
            "Verifier must identify claims directly from the report and must not "
            "treat the missing ledger as evidence that the report is incorrect."
        ),
    }
    output_path.write_text(
        json.dumps(fallback, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("WARNING: Ground-truth comparison unavailable; continuing to verifier.")
    print(error_text)
    return fallback


if __name__ == "__main__":
    researcher_instructions = ROOT / "agents/researcher/AGENTS.md"
    verifier_instruction = ROOT / "agents/verifier/AGENTS.md"

    task = """
    Research the history of the Linux kernel.

    Identify five important milestones.
    Explain why each was significant.
    Include reliable source references.
    Use the supplied ground-truth dataset as a reference, but independently
    verify important claims and do not assume the dataset is infallible.
    Include the required structured Claim Ledger in your report.
    """

    researcher_output_dir = launch_agent(
        name="researcher",
        model="ocak/Qwen4-35B-A3B-UD-IQ4_XS",
        instructions=researcher_instructions,
        task=task,
        extra_files={"Ground-truth reference dataset": GROUND_TRUTH},
    )
    research_report_path = researcher_output_dir / "output.txt"
    research_report = research_report_path.read_text(encoding="utf-8")

    comparison_path = researcher_output_dir / "ground_truth_comparison.json"
    comparison_result = run_ground_truth_comparison(
        research_report_path, comparison_path
    )
    comparison_report = json.dumps(
        comparison_result, indent=2, ensure_ascii=False
    )

    verifier_task = f"""
    Independently verify the following research report.

    Check its factual claims and source references. Identify inaccuracies,
    unsupported claims, and missing context. Use the deterministic comparison
    output as triage information only; it is not proof of correctness.

    If comparison status is LEDGER_MISSING_OR_INVALID, identify the important
    factual claims yourself from the report. Complete the normal independent
    verification. Do not interpret the missing ledger as a research failure.

    RESEARCH REPORT:
    {research_report}

    DETERMINISTIC GROUND-TRUTH COMPARISON:
    {comparison_report}
    """

    launch_agent(
        name="verifier",
        model="claude-agent/claude-opus-4-8",
        instructions=verifier_instruction,
        task=verifier_task,
        timeout=3600,
    )
