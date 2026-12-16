#!/usr/bin/env python3
"""Behavioral checks for init_ops using an isolated app repository."""
import pathlib
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
INIT_OPS = ROOT / ".skills/agent-orchestration/scripts/init_ops.py"
CALLER_TEMPLATE = ROOT / ".agent/templates/ops.yml"
FILTER_SOURCE = ROOT / ".skills/agent-orchestration/scripts/ops_task_filter.py"


def run_init(repo):
    return subprocess.run(
        ["python3", str(INIT_OPS), "--repo", str(repo), "--project", "Demo App"],
        text=True,
        capture_output=True,
        check=False,
    )


def main():
    with tempfile.TemporaryDirectory(prefix="init-ops-test-") as temp:
        repo = pathlib.Path(temp)
        first = run_init(repo)
        assert first.returncode == 0, first.stdout + first.stderr

        caller = repo / ".github/workflows/ops.yml"
        helper = repo / ".github/scripts/ops_task_filter.py"
        assert caller.is_file(), "init_ops did not install the optional Ops caller workflow"
        assert CALLER_TEMPLATE.is_file(), "the gateway caller template is missing"
        assert caller.read_bytes() == CALLER_TEMPLATE.read_bytes(), "installed caller differs from its gateway template"
        assert helper.is_file(), "init_ops did not install the local Ops task filter"
        assert helper.read_bytes() == FILTER_SOURCE.read_bytes(), "installed task filter differs from the gateway helper"
        plan = (repo / ".ops/PLAN.md").read_text(encoding="utf-8")
        assert not re.search(r"(?m)^\|\s*T-\d+\s*\|", plan), "starter plan contains a preassigned task"
        assert not list((repo / ".ops/tasks").glob("T-*.md")), "init_ops created a sample task card"

        protected = {
            repo / ".ops/README.md": "owner README; preserve exactly\n",
            repo / ".ops/PLAN.md": "owner plan; preserve exactly\n",
            caller: "owner workflow; preserve exactly\n",
            helper: "owner helper; preserve exactly\n",
        }
        for path, contents in protected.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(contents, encoding="utf-8")

        second = run_init(repo)
        assert second.returncode == 0, second.stdout + second.stderr
        for path, contents in protected.items():
            assert path.read_text(encoding="utf-8") == contents, f"init_ops overwrote existing file: {path.relative_to(repo)}"

    print("init_ops behavioral checks: caller and local filter installed; existing files preserved")


if __name__ == "__main__":
    main()
