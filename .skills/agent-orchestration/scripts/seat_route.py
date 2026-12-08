#!/usr/bin/env python3
"""Seat router: when a seat dies (quota, timeout, 5xx), pick the next seat and print the exact prompt.

Registry v2 (anonymous): {"version": 2, "seats": ["seatA", "seatB", ...]} — ids only, no model names,
no tiers, no roles, no capabilities. The owner keeps the seat-to-model mapping outside the repository.
Seats are tried in registry order, skipping those whose cooldown is open.

Usage:
  python3 seat_route.py [--repo .] [--task T-07] [--failure daily|429|timeout|5xx]
                        [--seat seatB --record] [--json] [--repo-name owner/name]

--record appends the failure to <ops-dir>/SEAT_FAILURES.log so the next routing skips a dead seat.
Cooldown windows: daily limit -> 24 h, 429 -> 30 min, timeout -> 15 min, 5xx -> 15 min.

Legacy v1 registries ({"roles": ..., "seats": {id: spec}}) still route by --role, unchanged.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ops_common import load_json  # noqa: E402

COOLDOWN_HOURS = {"daily": 24.0, "429": 0.5, "timeout": 0.25, "5xx": 0.25, "unknown": 0.25}
REASONS = ("daily", "429", "timeout", "5xx", "unknown")

PROMPT_V2 = (
    "نفّذ المهمة {task} في المستودع {repo}. اقرأ AGENTS.md ثم LANGUAGE_POLICY.md ثم البطاقة: {card_url}. "
    "اعمل على الفرع {branch} فقط، داخل lane البطاقة، ولا تلمس المسارات المجمّدة ولا main. "
    "حدّث واجهة بطاقتك في نفس الـPR وافتحه بسطر Ops-Task: {task}. الملفات غير التقنية بالعربية. "
    "عند انتهاء الرصيد اكتب resume_hint في البطاقة قبل التوقف."
)
RESUME_V2 = ("أعد بناء الحالة من البطاقة، نفّذ الفرق فقط، أكمل من آخر commit مدفوع، "
             "ولا تعد الأجزاء المنتهية.")


def default_registry():
    return pathlib.Path(__file__).resolve().parent.parent / "assets" / "seats.json"


def load_registry(repo, ops_dir):
    for candidate in (pathlib.Path(repo) / "seats.json",
                      pathlib.Path(ops_dir) / "seats.json",
                      default_registry()):
        data = load_json(candidate)
        if data:
            return data, str(candidate)
    return {}, ""


def parse_failures(path):
    p = pathlib.Path(path)
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fields, stamp = {}, ""
        for token in line.split():
            if "=" in token:
                k, _, v = token.partition("=")
                fields[k] = v
            elif not stamp:
                stamp = token
        if "seat" in fields:
            entry = {"stamp": stamp}
            entry.update(fields)
            out.append(entry)
    return out


def parse_stamp(text):
    if not text:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.datetime.strptime(text, fmt).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
    return None


def seat_is_cooling(failures, seat, now):
    """True when the seat failed recently with a reason whose cooldown has not expired."""
    last = None
    for entry in failures:
        if entry.get("seat") != seat:
            continue
        when = parse_stamp(entry.get("stamp", ""))
        if when is None:
            continue
        if last is None or when > last[0]:
            last = (when, entry.get("reason", "unknown"))
    if last is None:
        return False, 0.0
    hours = COOLDOWN_HOURS.get(last[1], 0.25)
    remaining = (now - last[0]).total_seconds() / 3600.0
    return remaining < hours, hours - remaining


def remote_name(repo):
    try:
        out = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"],
                             capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""
    if not out:
        return ""
    out = out.rstrip("/")
    if out.endswith(".git"):
        out = out[:-4]
    if ":" in out and "/" not in out.split(":")[-1]:
        return out.split(":")[-1]
    parts = out.split("/")
    return "/".join(parts[-2:]) if len(parts) >= 2 else ""


def render_prompt(template, ctx):
    out = template or ""
    for key, value in ctx.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def pick(chain, failures, now):
    picked, skipped = None, []
    for seat_id in chain:
        cooling, remaining = seat_is_cooling(failures, seat_id, now)
        if cooling:
            skipped.append((seat_id, "cooling down, %.1f h left" % remaining))
            continue
        picked = seat_id
        break
    return picked, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", default="", help="legacy v1 registries only; ignored for v2 (anonymous seats)")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--ops-dir", default="")
    ap.add_argument("--task", default="")
    ap.add_argument("--failure", default="unknown", choices=REASONS)
    ap.add_argument("--seat", default="", help="the seat that just failed (used with --record)")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--repo-name", default="")
    ap.add_argument("--base-branch", default="main")
    args = ap.parse_args()

    repo = pathlib.Path(args.repo).resolve()
    ops_dir = pathlib.Path(args.ops_dir) if args.ops_dir else repo / ".ops"
    if not ops_dir.is_absolute():
        ops_dir = repo / ops_dir
    registry, registry_path = load_registry(repo, ops_dir)
    failures = parse_failures(ops_dir / "SEAT_FAILURES.log")
    now = datetime.datetime.now(datetime.timezone.utc)

    if args.record:
        log = ops_dir / "SEAT_FAILURES.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write("%s seat=%s role=%s task=%s reason=%s\n" % (
                now.strftime("%Y-%m-%dT%H:%M:%SZ"), args.seat or "-", args.role or "-",
                args.task or "-", args.failure))

    repo_name = args.repo_name or remote_name(repo) or "owner/repo"
    card_url = ("https://raw.githubusercontent.com/%s/%s/.ops/tasks/%s.md"
                % (repo_name, args.base_branch, args.task)) if args.task else ""
    ctx = {"task": args.task or "T-xx", "repo": repo_name, "seat": "",
           "card_url": card_url or "the task card in .ops/tasks/",
           "branch": "agent/seatX/" + (args.task or "T-xx")}

    # ---- legacy v1 registry: roles + chains + seat specs ----
    if registry.get("roles"):
        roles = registry["roles"]
        if args.role not in roles:
            print("unknown role: " + args.role + " (known: " + ", ".join(sorted(roles)) + ")", file=sys.stderr)
            return 2
        role = roles[args.role]
        picked, skipped = pick(role.get("chain") or [], failures, now)
        if picked is None:
            print("every seat in the chain for role " + args.role + " is cooling down:", file=sys.stderr)
            for seat_id, why in skipped:
                print("  - " + seat_id + ": " + why, file=sys.stderr)
            return 3
        seat_spec = (registry.get("seats") or {}).get(picked) or {}
        ctx["seat"] = picked
        ctx["branch"] = "agent/" + picked + "/" + (args.task or "T-xx")
        prompt = render_prompt(role.get("prompt", ""), ctx)
        if args.json:
            print(json.dumps({"version": 1, "role": args.role, "seat": picked, "seat_spec": seat_spec,
                              "skipped": skipped, "prompt": prompt, "card_url": card_url,
                              "failure": args.failure, "registry": registry_path}, indent=2))
            return 0
        print("ROLE     : " + args.role)
        print("SEAT     : " + picked + "  (tier " + str(seat_spec.get("tier", "?")) + ", "
              + str(seat_spec.get("tools", "?")) + ")")
        for seat_id, why in skipped:
            print("SKIPPED  : " + seat_id + " (" + why + ")")
        print("")
        print("PASTE THIS TO THE SEAT:")
        print(prompt)
        print("")
        print("RESUME   : reconstruct the state, act on the delta only, continue from the last pushed",
              "commit, do not redo the DONE parts. Card: " + (card_url or "(no task id given)"))
        return 0

    # ---- v2 registry: anonymous ids, registry order = failover order ----
    seat_list = registry.get("seats")
    if not isinstance(seat_list, list) or not seat_list:
        print("registry has no seat list (v2) and no roles (v1): " + registry_path, file=sys.stderr)
        return 2
    picked, skipped = pick([str(s) for s in seat_list], failures, now)
    if picked is None:
        print("every seat is cooling down:", file=sys.stderr)
        for seat_id, why in skipped:
            print("  - " + seat_id + ": " + why, file=sys.stderr)
        print("Wait for a cooldown to expire, or add a fresh seat id to the registry.", file=sys.stderr)
        return 3
    ctx["seat"] = picked
    ctx["branch"] = "agent/" + picked + "/" + (args.task or "T-xx")
    prompt = render_prompt(PROMPT_V2, ctx)
    if args.json:
        print(json.dumps({"version": 2, "seat": picked, "skipped": skipped, "prompt": prompt,
                          "card_url": card_url, "branch": ctx["branch"], "failure": args.failure,
                          "registry": registry_path}, indent=2, ensure_ascii=False))
        return 0
    print("SEAT     : " + picked)
    for seat_id, why in skipped:
        print("SKIPPED  : " + seat_id + " (" + why + ")")
    print("BRANCH   : " + ctx["branch"])
    print("")
    print("PASTE THIS TO THE SEAT:")
    print(prompt)
    print("")
    print("RESUME   : " + RESUME_V2 + " Card: " + (card_url or "(no task id given)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
