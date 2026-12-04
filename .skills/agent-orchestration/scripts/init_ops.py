#!/usr/bin/env python3
"""Create the .ops/ coordination layer inside an app repository.

Usage:
  python3 init_ops.py --repo . [--project "My App"] [--ops-dir .ops] [--force]

Creates the files that the owner and the seats need, without touching anything that
already exists. It never overwrites a file unless --force is given.
"""
import argparse
import pathlib
import shutil
import sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "templates"
ASSETS = SKILL / "assets"


def write(path, content, force, report):
    if path.exists() and not force:
        report.append("kept    " + str(path) + " (exists)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    report.append("created " + str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--project", default="")
    ap.add_argument("--ops-dir", default=".ops")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    repo = pathlib.Path(args.repo).resolve()
    ops_dir = repo / args.ops_dir
    project = args.project or repo.name
    report = []

    readme = (TEMPLATES / "OPS_README.md").read_text(encoding="utf-8")
    readme = readme.replace("<project>", project)
    write(ops_dir / "README.md", readme, args.force, report)

    plan = (TEMPLATES / "PLAN.md").read_text(encoding="utf-8")
    plan = plan.replace("<project>", project)
    write(ops_dir / "PLAN.md", plan, args.force, report)

    frozen = (TEMPLATES / "FROZEN.txt").read_text(encoding="utf-8")
    write(ops_dir / "frozen.txt", frozen, args.force, report)

    seats = (ASSETS / "seats.json").read_text(encoding="utf-8")
    write(ops_dir / "seats.json", seats, args.force, report)

    tasks = ops_dir / "tasks"
    if not tasks.is_dir():
        tasks.mkdir(parents=True, exist_ok=True)
        (tasks / ".gitkeep").write_text("", encoding="utf-8")
        report.append("created " + str(tasks))
    else:
        report.append("kept    " + str(tasks) + " (exists)")

    log = ops_dir / "SEAT_FAILURES.log"
    if not log.exists() or args.force:
        log.write_text("# seat failures: <timestamp> seat=<id> role=<role> task=<id> reason=<daily|429|timeout|5xx>\n"
                       "# the router skips a seat while its cooldown window is open\n", encoding="utf-8")
        report.append("created " + str(log))
    else:
        report.append("kept    " + str(log) + " (exists)")

    for line in report:
        print(line)
    print("init_ops: done in " + str(ops_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())