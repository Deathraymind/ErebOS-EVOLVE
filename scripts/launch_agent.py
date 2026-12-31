import subprocess
from pathlib import Path
from datetime import datetime

MODEL = "ocak/Qwen4-35B-A3B-UD-IQ4_XS"

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"


def launch_agent(task: str):

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    output_dir = RUNS / timestamp
    output_dir.mkdir(parents=True)

    command = ["opencode", "run", "--model", MODEL, task]

    print("Launching Researcher...")

    result = subprocess.run(command, cwd=ROOT, text=True, timeout=1800)

    (output_dir / "output.txt").write_text(result.stdout, encoding="utf-8")

    (output_dir / "stderr.txt").write_text(result.stderr, encoding="utf-8")

    print("Agent finished.")
    print("Exit code:", result.returncode)
    print("Saved to:", output_dir)


if __name__ == "__main__":

    task = """
    Research the history of the Linux kernel.

    Identify five important milestones.
    Explain why each was significant.
    Include reliable source references.
    """

    launch_agent(task)
