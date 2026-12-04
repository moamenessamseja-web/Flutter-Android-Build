#!/usr/bin/env python3
"""Ops gate: enforce the task contract on a Pull Request.

Usage:
  python3 ops_gate.py --repo . --base SHA --head SHA [--task T-07] [--branch NAME]
                       [--pr-body-file FILE] [--ops-dir .ops] [--files a,b,c]

Checks (ERROR = the PR must not merge):
  1. a task id is identified (argument, PR body "Ops-Task: T-xx", or branch name)
  2. every changed file is inside the lane of that card (disjoint ownership)
  3. no changed file is inside a frozen path (.ops/frozen.txt or the card)
  4. the card itself was updated in the same PR (state/seat/resume_hint)
  5. the card state is one of the allowed words, and done needs a green CI

State files (.ops/**, .agent/**) and pubspec.lock are always allowed.
"""
import argparse
import os
import pathlib
import re
re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ops_common import (VALID_STATES, as_list, load_cards, matches_any,  # noqa: E402
                        read_lines)

ALWAYS_ALLOWED = (".ops/", ".agent/", "pubspec.lock")


class Report:
    def __init__(self):
        self.errors = []
        self.warns = []
        self.lines = []

    def ok(self, text):
        self.lines.append("- PASS: " + text)

    def error(self, text):
        self.errors.append(text)
        self.lines.append("- FAIL: " + text)
        print("::error title=Ops gate::" + text.replace("%", "%25").replace(":", "%3A"))

    def warn(self, text):
        self.warns.append(text)
        self.lines.append("- WARN: " + text)
        print("::warning title=Ops gate::" + text.replace("%", "%25").replace(":", "%3A"))


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True).stdout


def changed_files(repo, base, head, fallback):
    if fallback:
        return [f.strip() for f in fallback.split(",") if f.strip()]
    if base and head:
        out = git(repo, "diff", "--name-only", base, head)
        return [f.strip() for f in out.splitlines() if f.strip()]
    return []


def find_task(body_text, branch, explicit, cards):
    """Return (task_id, source). Empty task_id means no task could be identified."""
    if explicit:
        if explicit.strip().lower() == "none":
            return "", "argument (no task)"
        return explicit.strip(), "argument"
    match = re.search(r"^\s*Ops-Task:\s*(\S+)", body_text or "", re.I | re.M)
    if match:
        value = match.group(1).strip()
        if value.lower() == "none":
            return "", "PR body (no task)"
        return value, "PR body"
    for candidate in [c["id"] for c in cards]:
        if branch and re.search(re.escape(candidate), branch):
            return candidate, "branch name"
    return "", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--ops-dir", default="")
    ap.add_argument("--base", default=os.environ.get("OPS_BASE", ""))
    ap.add_argument("--head", default=os.environ.get("OPS_HEAD", ""))
    ap.add_argument("--task", default=os.environ.get("OPS_TASK", ""))
    ap.add_argument("--branch", default=os.environ.get("OPS_BRANCH", os.environ.get("GITHUB_HEAD_REF", "")))
    ap.add_argument("--pr-body-file", default=os.environ.get("OPS_PR_BODY_FILE", ""))
    ap.add_argument("--files", default=os.environ.get("OPS_FILES", ""))
    ap.add_argument("--report-file", default="")
    args = ap.parse_args()

    repo = pathlib.Path(args.repo).resolve()
    ops_dir = pathlib.Path(args.ops_dir) if args.ops_dir else repo / ".ops"
    if not ops_dir.is_absolute():
        ops_dir = repo / ops_dir
    rep = Report()

    cards = load_cards(ops_dir)
    if not cards:
        rep.warn("no task cards found in " + str(ops_dir / "tasks") + " - the ops gate is inactive")
        print("\n".join(rep.lines))
        return 0

    body_text = ""
    if args.pr_body_file and pathlib.Path(args.pr_body_file).is_file():
        body_text = pathlib.Path(args.pr_body_file).read_text(encoding="utf-8", errors="replace")
    task_id, source = find_task(body_text, args.branch, args.task, cards)

    if not task_id:
        if re.search(r"^\s*Ops-Task:\s*none", body_text or "", re.I | re.M):
            rep.warn("PR declares Ops-Task: none - no ownership check was possible")
            print("\n".join(rep.lines))
            return 0
        rep.error("no task id found: pass --task, add the PR body line Ops-Task: T-xx, or name the branch agent/<seat>/<T-xx>")
        print("\n".join(rep.lines))
        return 1

    card = next((c for c in cards if c["id"] == task_id), None)
    if card is None:
        rep.error("task " + task_id + " has no card in " + str(ops_dir / "tasks"))
        print("\n".join(rep.lines))
        return 1
    rep.ok("task " + task_id + " identified from " + source)

    files = changed_files(repo, args.base, args.head, args.files)
    if not files:
        rep.warn("no changed files detected - nothing to check")
        print("\n".join(rep.lines))
        return 0

    lane = as_list(card.get("lane"))
    frozen = read_lines(ops_dir / "frozen.txt") + as_list(card.get("frozen"))
    card_rel = os.path.relpath(card["_path"], str(repo)).replace(os.sep, "/")

    if not lane:
        rep.warn("card " + task_id + " declares no lane - ownership is not enforced for this PR")

    violations = []
    frozen_hits = []
    for path in files:
        if path.startswith(ALWAYS_ALLOWED) or path in ALWAYS_ALLOWED:
            continue
        if lane and not matches_any(path, lane):
            violations.append(path)
        if frozen and matches_any(path, frozen):
            frozen_hits.append(path)

    if violations:
        rep.error("files outside the lane of " + task_id + ": " + ", ".join(sorted(violations)))
    elif lane:
        rep.ok("all changed files are inside the lane of " + task_id)

    if frozen_hits:
        rep.error("frozen paths were modified: " + ", ".join(sorted(frozen_hits)))
    elif frozen:
        rep.ok("no frozen path was touched")

    if card_rel not in files:
        rep.error("card " + card_rel + " was not updated in this PR - update its front-matter (state, seat, resume_hint) in the same PR")
    else:
        rep.ok("card " + card_rel + " updated in this PR")

    state = (card.get("state") or "").strip()
    if state not in VALID_STATES:
        rep.error("card state is not one of " + ", ".join(VALID_STATES))
    else:
        rep.ok("card state is " + state)
    if state == "done":
        if (card.get("ci") or "").strip().lower() != "green":
            rep.warn("card says done but ci is not green - done needs a green CI")
        if not (card.get("pr") or "").strip():
            rep.warn("card says done but carries no PR number")

    print("\n".join(rep.lines))
    if args.report_file:
        pathlib.Path(args.report_file).write_text("\n".join(rep.lines) + "\n", encoding="utf-8")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
