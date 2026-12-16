#!/usr/bin/env python3
"""Exercise the actual PR-event task marker filter against realistic payloads."""
import json
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILTER = ROOT / ".skills/agent-orchestration/scripts/ops_task_filter.py"


def run_event(body):
    with tempfile.TemporaryDirectory(prefix="ops-task-filter-test-") as temp:
        folder = pathlib.Path(temp)
        event = folder / "event.json"
        output = folder / "github-output.txt"
        event.write_text(json.dumps({"pull_request": {"body": body}}), encoding="utf-8")
        result = subprocess.run(
            ["python3", str(FILTER), "--event", str(event), "--output", str(output)],
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return output.read_text(encoding="utf-8")


def main():
    assert run_event("Summary\n\nOps-Task: T-02\n") == "task_id=T-02\n"
    assert run_event("Ordinary single-agent PR; no Ops card.\n") == "task_id=\n"
    assert run_event("Ops-Task: none\n") == "task_id=\n"
    assert run_event("Ops-Task: T-x\n") == "task_id=\n"
    assert run_event("Mentioning Ops-Task: T-04 in prose is not a declaration.\n") == "task_id=\n"
    assert run_event("Ops-Task: T-02\nOps-Task: T-03\n") == "task_id=\n"
    print("ops task-filter behavioral checks: exact unique declaration required")


if __name__ == "__main__":
    main()
