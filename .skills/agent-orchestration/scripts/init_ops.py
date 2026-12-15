#!/usr/bin/env python3
"""Create the .ops/ coordination layer inside an app repository.

Usage:
  python3 init_ops.py --repo . --project "My App"

Creates the files that the owner and the seats need, without touching anything that
already exists, including the optional Ops caller workflow.
"""
import argparse
import pathlib
import shutil
import sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "templates"
ASSETS = SKILL / "assets"
GATEWAY = SKILL.parents[1]


def write(path, content, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
    except FileExistsError:
        report.append("kept    " + str(path) + " (exists)")
        return
    report.append("created " + str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--project", default="")
    ap.add_argument("--ops-dir", default=".ops")
    args = ap.parse_args()

    repo = pathlib.Path(args.repo).resolve()
    ops_dir = repo / args.ops_dir
    project = args.project or repo.name
    report = []

    readme = (TEMPLATES / "OPS_README.md").read_text(encoding="utf-8")
    readme = readme.replace("<project>", project)
    write(ops_dir / "README.md", readme, report)

    plan = (TEMPLATES / "PLAN.md").read_text(encoding="utf-8")
    plan = plan.replace("<project>", project)
    write(ops_dir / "PLAN.md", plan, report)

    frozen = (TEMPLATES / "FROZEN.txt").read_text(encoding="utf-8")
    write(ops_dir / "frozen.txt", frozen, report)

    seats = (ASSETS / "seats.json").read_text(encoding="utf-8")
    write(ops_dir / "seats.json", seats, report)

    caller = (GATEWAY / ".agent/templates/ops.yml").read_text(encoding="utf-8")
    write(repo / ".github/workflows/ops.yml", caller, report)

    task_filter = (SKILL / "scripts/ops_task_filter.py").read_text(encoding="utf-8")
    write(repo / ".github/scripts/ops_task_filter.py", task_filter, report)

    tasks = ops_dir / "tasks"
    if not tasks.is_dir():
        tasks.mkdir(parents=True, exist_ok=True)
        (tasks / ".gitkeep").write_text("", encoding="utf-8")
        report.append("created " + str(tasks))
    else:
        report.append("kept    " + str(tasks) + " (exists)")

    log = ops_dir / "SEAT_FAILURES.log"
    write(log, "# سجل موت المقاعد: <timestamp> seat=<id> task=<id> reason=<daily|429|timeout|5xx>\n"
          "# الراوتر يتخطى المقعد طوال فترة التهدئة الخاصة به\n", report)

    for line in report:
        print(line)
    print("init_ops: done in " + str(ops_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
