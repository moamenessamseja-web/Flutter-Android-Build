#!/usr/bin/env python3
"""Expose a task id only for one exact Ops-Task declaration in a PR event."""
import argparse
import json
import pathlib
import re

MARKER = re.compile(r"^\s*Ops-Task\s*:", re.IGNORECASE)
VALID = re.compile(r"^\s*Ops-Task\s*:\s*(T-\d+)\s*$", re.IGNORECASE)


def declared_task(event):
    pull_request = event.get("pull_request")
    if not isinstance(pull_request, dict):
        return ""
    body = pull_request.get("body")
    if not isinstance(body, str):
        return ""

    declarations = [line for line in body.splitlines() if MARKER.match(line)]
    if len(declarations) != 1:
        return ""
    match = VALID.fullmatch(declarations[0])
    return match.group(1).upper() if match else ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", required=True, help="Path to GITHUB_EVENT_PATH JSON")
    parser.add_argument("--output", required=True, help="Path to GITHUB_OUTPUT")
    args = parser.parse_args()

    event = json.loads(pathlib.Path(args.event).read_text(encoding="utf-8"))
    task_id = declared_task(event)
    with pathlib.Path(args.output).open("a", encoding="utf-8") as output:
        output.write("task_id=" + task_id + "\n")
    print("explicit Ops task:" + (" " + task_id if task_id else " none"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
