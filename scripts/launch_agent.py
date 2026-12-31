import subprocess
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"


def launch_agent(name, model, instructions, task):

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    output_dir = RUNS / f"{name}-{timestamp}"
    output_dir.mkdir(parents=True)

    prompt = f"""
    Follow these agent instructions:

    {instructions.read_text(encoding="utf-8")}

    Your assigned task:

    {task}
    """

    command = ["opencode", "run", "--model", model, prompt]

    print(f"Launching {name}...")

    result = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, timeout=1800
    )
    (output_dir / "output.txt").write_text(result.stdout, encoding="utf-8")

    (output_dir / "stderr.txt").write_text(result.stderr, encoding="utf-8")
    print(f"{name} finished.")
    print("Exit code:", result.returncode)
    print("Saved to:", output_dir)


if __name__ == "__main__":

    researcher_instructions = ROOT / "agents/researcher/AGENTS.md"

    task = """
    Research the history of the Linux kernel.

    Identify five important milestones.
    Explain why each was significant.
    Include reliable source references.
    """

    launch_agent(
        name="researcher",
        model="ocak/Qwen4-35B-A3B-UD-IQ4_XS",
        instructions=researcher_instructions,
        task=task,
    )
