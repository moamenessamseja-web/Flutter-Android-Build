#!/usr/bin/env python3
"""Evaluate the caller's actual GitHub job conditions against representative events."""
import pathlib
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
CALLER = ROOT / ".agent/templates/ops.yml"
FILTER = ROOT / ".skills/agent-orchestration/scripts/ops_task_filter.py"


def job_block(text, name):
    match = re.search(rf"(?ms)^  {re.escape(name)}:\n(.*?)(?=^  [A-Za-z0-9_-]+:|\Z)", text)
    assert match, f"caller has no {name} job"
    return match.group(1)


def job_condition(text, name):
    block = job_block(text, name)
    match = re.search(r"(?m)^    if:\s*\$\{\{\s*(.*?)\s*\}\}\s*$", block)
    assert match, f"caller job {name} has no explicit condition"
    return match.group(1)


def task_id_for(body):
    import json
    with tempfile.TemporaryDirectory(prefix="ops-caller-test-") as temp:
        event = pathlib.Path(temp) / "event.json"
        output = pathlib.Path(temp) / "output.txt"
        event.write_text(json.dumps({"pull_request": {"body": body}}), encoding="utf-8")
        result = subprocess.run(
            ["python3", str(FILTER), "--event", str(event), "--output", str(output)],
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return output.read_text(encoding="utf-8").strip().removeprefix("task_id=")


def evaluate(condition, event_name, action="", merged=False, task_id=""):
    values = {
        "github.event_name": repr(event_name),
        "github.event.action": repr(action),
        "github.event.pull_request.merged": "True" if merged else "False",
        "needs.ops-task.outputs.task_id": repr(task_id),
    }
    expression = condition
    for token, value in values.items():
        expression = expression.replace(token, value)
    expression = expression.replace("&&", " and ").replace("||", " or ")
    expression = re.sub(r"\btrue\b", "True", expression, flags=re.IGNORECASE)
    expression = re.sub(r"\bfalse\b", "False", expression, flags=re.IGNORECASE)
    return bool(eval(expression, {"__builtins__": {}}, {}))


def main():
    workflow = CALLER.read_text(encoding="utf-8")
    gate = job_condition(workflow, "ops-gate")
    ledger = job_condition(workflow, "ops-ledger")
    task_job = job_block(workflow, "ops-task")
    assert "steps.filter.outputs.task_id" in task_job, "task filter output is not exposed to caller jobs"
    assert "ops_task_filter.py" in task_job, "caller does not execute the tested task filter"
    assert "actions/checkout@v4" in task_job, "caller does not check out the app's local helper"
    assert ".github/scripts/ops_task_filter.py" in task_job, "caller does not execute the installed local helper"
    assert "raw.githubusercontent.com" not in task_job, "caller downloads a helper that may not exist in the pinned tag"
    assert re.search(r"(?m)^        id: filter\s*$", task_job), "caller output refers to a missing filter step id"

    valid = task_id_for("Change summary\nOps-Task: T-02\n")
    ordinary = task_id_for("Single-agent change; no task card.\n")
    malformed = task_id_for("Ops-Task: T-x\n")

    cases = [
        ("ordinary PR", gate, ("pull_request", "opened", False, ordinary), False),
        ("marked PR", gate, ("pull_request", "opened", False, valid), True),
        ("marked PR before merge", ledger, ("pull_request", "synchronize", False, valid), False),
        ("marked merged PR", ledger, ("pull_request", "closed", True, valid), True),
        ("unmarked merged PR", ledger, ("pull_request", "closed", True, ordinary), False),
        ("malformed marker", gate, ("pull_request", "opened", False, malformed), False),
        ("manual ledger dispatch", ledger, ("workflow_dispatch", "", False, ""), True),
        ("manual dispatch does not run gate", gate, ("workflow_dispatch", "", False, ""), False),
    ]
    for label, condition, args, expected in cases:
        actual = evaluate(condition, *args)
        assert actual is expected, f"{label}: condition returned {actual}, expected {expected}"
    print("Ops caller behavior: gate only for marked PRs; ledger only for marked merges or manual dispatch")


if __name__ == "__main__":
    main()
