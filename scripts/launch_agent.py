import hashlib
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
MODEL = "ocak/Qwen4-35B-A3B-UD-IQ4_XS"


def decode_partial_output(value):
    """TimeoutExpired may expose bytes even when text=True was requested."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def launch_agent(name, model, instructions, task, run_dir, timeout=1800):
    output_dir = run_dir / name
    output_dir.mkdir(parents=True, exist_ok=False)

    prompt = f"""
Follow these agent instructions:

{instructions.read_text(encoding="utf-8")}

Your assigned task:

{task}
"""

    command = ["opencode", "run", "--model", model, prompt]

    started_at = datetime.now().astimezone()
    start_clock = time.perf_counter()
    print(f"Launching {name} (timeout: {timeout}s)...")

    stdout = ""
    stderr = ""
    return_code = None
    timed_out = False
    failure = None

    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        stdout = result.stdout or ""
        stderr = result.stderr or ""
        return_code = result.returncode
    except subprocess.TimeoutExpired as error:
        timed_out = True
        stdout = decode_partial_output(error.stdout)
        stderr = decode_partial_output(error.stderr)
        failure = f"Timed out after {timeout} seconds."
    except OSError as error:
        failure = f"Could not launch OpenCode: {error}"

    duration_seconds = time.perf_counter() - start_clock
    finished_at = datetime.now().astimezone()

    # Always save whatever output exists, including partial output after a timeout.
    output_file = output_dir / "output.txt"
    stderr_file = output_dir / "stderr.txt"
    output_file.write_text(stdout, encoding="utf-8")
    stderr_file.write_text(stderr, encoding="utf-8")

    if timed_out:
        status = "timed_out"
    elif failure or return_code != 0:
        status = "failed"
    else:
        status = "completed"

    metrics = {
        "agent": name,
        "model": model,
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "duration_seconds": round(duration_seconds, 3),
        "timeout_seconds": timeout,
        "status": status,
        "exit_code": return_code,
        "timed_out": timed_out,
        "stdout_bytes": len(stdout.encode("utf-8")),
        "stderr_bytes": len(stderr.encode("utf-8")),
        "tokens": {
            "input": None,
            "output": None,
            "reasoning": None,
            "cache_read": None,
            "cache_write": None,
        },
        "opencode_session_id": None,
        "notes": "Token usage and session ID are not yet collected by this runner.",
        "error": failure,
    }

    (output_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n",
        encoding="utf-8",
    )

    minutes, seconds = divmod(duration_seconds, 60)
    print(f"{name} status: {status}")
    print(f"{name} duration: {int(minutes)}m {seconds:.1f}s")
    print(f"Saved to: {output_dir}")

    if timed_out:
        raise TimeoutError(f"{name} timed out. Partial output and metrics were saved to {output_dir}")
    if failure or return_code != 0:
        raise RuntimeError(f"{name} failed (exit code: {return_code}). See {output_dir}")

    return output_dir


if __name__ == "__main__":
    timestamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S-%f")
    run_dir = RUNS / f"experiment-{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=False)

    researcher_instructions = ROOT / "agents/researcher/AGENTS.md"
    verifier_instructions = ROOT / "agents/verifier/AGENTS.md"

    task = """
Research the history of the Linux kernel.

Identify five important milestones.
Explain why each was significant.
Include reliable source references.
"""

    researcher_output_dir = launch_agent(
        name="researcher",
        model=MODEL,
        instructions=researcher_instructions,
        task=task,
        run_dir=run_dir,
        timeout=1800,
    )

    research_report = (researcher_output_dir / "output.txt").read_text(
        encoding="utf-8"
    )
    report_sha256 = hashlib.sha256(research_report.encode("utf-8")).hexdigest()

    verifier_task = f"""
Independently verify the exact research report included below.

First, confirm that you received the complete report. Do not substitute another
report or rely on a previous run. Verify the claims and source references in
this report only.

Research report SHA-256 (identity check, not a source):
{report_sha256}

Research report:
{research_report}
"""

    # Preserve the exact verifier input so every review is auditable.
    (run_dir / "verifier_input.txt").write_text(verifier_task, encoding="utf-8")

    verifier_output_dir = launch_agent(
        name="verifier",
        model=MODEL,
        instructions=verifier_instructions,
        task=verifier_task,
        run_dir=run_dir,
        timeout=3600,
    )

    manifest = {
        "experiment": run_dir.name,
        "task": task.strip(),
        "model": MODEL,
        "researcher_report_sha256": report_sha256,
        "agents": {
            "researcher": str(researcher_output_dir.relative_to(run_dir)),
            "verifier": str(verifier_output_dir.relative_to(run_dir)),
        },
    }
    (run_dir / "experiment.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Experiment complete: {run_dir}")
