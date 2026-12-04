#!/usr/bin/env python3
"""Shared helpers for the ops orchestration scripts (ledger, gate, seat router).

Front-matter of a task card is YAML between the first two --- lines. Patterns
are globs where ** crosses directory boundaries, * does not, ? is one char.
"""
import json
import pathlib
import re

VALID_STATES = ("todo", "ready", "in_progress", "blocked", "done", "abandoned")
CARD_FIELDS = ("id", "title", "phase", "depends_on", "tier", "seat", "lane", "frozen",
                "state", "pr", "head_sha", "ci", "evidence", "resume_hint", "updated")


def parse_front_matter(path):
    """Return (meta_dict, body_str) for a markdown file with optional front matter."""
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    if lines[0].strip() != "---":
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text
    raw = "\n".join(lines[1:end])
    meta = {}
    try:
        import yaml  # PyYAML is present on GitHub runners
        meta = yaml.safe_load(raw) or {}
    except Exception:
        meta = _mini_yaml(raw)
    if not isinstance(meta, dict):
        meta = {}
    return meta, "\n".join(lines[end + 1:])


def _mini_yaml(raw):
    """Minimal fallback parser: key: value, inline lists [a, b], and - item lists."""
    meta, key = {}, None
    for line in raw.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if line.startswith(("  - ", "- ")) and key:
            meta.setdefault(key, [])
            if isinstance(meta[key], list):
                meta[key].append(line.split("-", 1)[1].strip().strip("\"'"))
            continue
        if ":" in line:
            k, _, v = line.partition(":")
            key = k.strip()
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                meta[key] = [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
            elif v:
                meta[key] = v.strip("\"'")
            else:
                meta[key] = []
    return meta


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    if not text:
        return []
    if text.startswith("[") and text.endswith("]"):
        return [x.strip().strip("\"'") for x in text[1:-1].split(",") if x.strip()]
    return [text]


def glob_to_regex(pattern):
    """Translate an ops glob to a regex. ** crosses /, * does not, ? is one char."""
    out, i, n = [], 0, len(pattern)
    while i < n:
        c = pattern[i]
        if pattern[i:i + 3] == "**/":
            out.append("(?:.*/)?")
            i += 3
            continue
        if pattern[i:i + 2] == "**":
            out.append(".*")
            i += 2
            continue
        if c == "*":
            out.append("[^/]*")
            i += 1
            continue
        if c == "?":
            out.append("[^/]")
            i += 1
            continue
        out.append(re.escape(c))
        i += 1
    return re.compile("^" + "".join(out) + "$")


def path_matches(path, pattern):
    """True when path is inside pattern. A pattern without wildcards also owns its subtree."""
    if not pattern:
        return False
    if any(ch in pattern for ch in "*?["):
        return bool(glob_to_regex(pattern).match(path))
    return path == pattern or path.startswith(pattern.rstrip("/") + "/")


def matches_any(path, patterns):
    return any(path_matches(path, p) for p in patterns)


def load_cards(ops_dir):
    """Load every task card under <ops_dir>/tasks, sorted by id."""
    tasks_dir = pathlib.Path(ops_dir) / "tasks"
    cards = []
    if not tasks_dir.is_dir():
        return cards
    for path in sorted(tasks_dir.glob("*.md")):
        meta, body = parse_front_matter(path)
        meta = {k: meta.get(k) for k in CARD_FIELDS}
        meta["id"] = meta.get("id") or path.stem
        meta["_path"] = str(path)
        meta["_body"] = body
        cards.append(meta)
    cards.sort(key=lambda c: _natural(c["id"]))
    return cards


def _natural(text):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", str(text))]


def load_json(path):
    p = pathlib.Path(path)
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def read_lines(path):
    p = pathlib.Path(path)
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out