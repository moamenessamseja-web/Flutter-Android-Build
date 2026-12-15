#!/usr/bin/env bash
# Self-test for the ops layer: ledger, gate and seat router.
# Run: bash fixtures/ops/run_tests.sh   (exit 0 = all green)
set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
SCRIPTS="$ROOT/.skills/agent-orchestration/scripts"
APP="$SCRIPT_DIR/app"
PY=python3
PASS=0
FAIL=0

pass() { PASS=$((PASS + 1)); echo "PASS: $1"; }
fail() { FAIL=$((FAIL + 1)); echo "FAIL: $1"; }

check_exit() {  # name expected_exit command...
  local name="$1" expected="$2"; shift 2
  local out rc
  out="$("$@" 2>&1)"; rc=$?
  if printf "%s" "$out" | grep -q "Traceback"; then
    fail "$name (the script crashed)"; printf "%s" "$out" | sed "s/^/      /" | head -20; return
  fi
  if [ "$rc" = "$expected" ]; then pass "$name (exit $rc)"; else
    fail "$name (exit $rc, expected $expected)"; echo "$out" | sed "s/^/      /" | head -20; fi
}

check_fails() {  # name needle command...   (must exit non-zero, print the needle, not crash)
  local name="$1" needle="$2"; shift 2
  local out rc
  out="$("$@" 2>&1)"; rc=$?
  if printf "%s" "$out" | grep -q "Traceback"; then
    fail "$name (the script crashed)"; printf "%s" "$out" | sed "s/^/      /" | head -20; return
  fi
  if [ "$rc" = "0" ]; then fail "$name (exited 0, expected a failure)"; return; fi
  if printf "%s" "$out" | grep -qF -- "$needle"; then pass "$name"; else
    fail "$name (missing: $needle)"; printf "%s" "$out" | sed "s/^/      /" | head -20; fi
}

check_contains() {  # name needle command...
  local name="$1" needle="$2"; shift 2
  local out
  out="$("$@" 2>&1)"
  if printf "%s" "$out" | grep -qF -- "$needle"; then pass "$name"; else
    fail "$name (missing: $needle)"; printf "%s" "$out" | sed "s/^/      /" | head -20; fi
}

echo "== ledger =="
STATE="$($PY "$SCRIPTS/ops_ledger.py" --repo "$APP" --json | $PY -c 'import json,sys; d=json.load(sys.stdin); [print(t["id"] + "=" + t["state"]) for t in d["tasks"]]')"
for pair in "T-01=done" "T-02=ready" "T-03=waiting" "T-04=in_progress"; do
  if printf "%s" "$STATE" | grep -qxF "$pair"; then
    pass "ledger state $pair";
  else
    fail "ledger state $pair"; printf "%s" "$STATE" | sed "s/^/      /" | head -40;
  fi
done

check_contains "ledger marks T-02 as READY" "| T-02 |" "$PY" "$SCRIPTS/ops_ledger.py" --repo "$APP"
check_contains "ledger keeps the resume hint" "task_item.dart written and pushed" "$PY" "$SCRIPTS/ops_ledger.py" --repo "$APP"

WORK="$(mktemp -d)"
cp -r "$APP" "$WORK/app"
check_exit "ledger --write creates LEDGER.md" 0 "$PY" "$SCRIPTS/ops_ledger.py" --repo "$WORK/app" --write
check_exit "ledger --check passes on a fresh ledger" 0 "$PY" "$SCRIPTS/ops_ledger.py" --repo "$WORK/app" --check
sed -i "s/^title: Home list screen/title: Home list screen (edited)/" "$WORK/app/.ops/tasks/T-02.md"
check_fails "ledger --check fails on a stale ledger" "stale" "$PY" "$SCRIPTS/ops_ledger.py" --repo "$WORK/app" --check

echo "== gate =="
check_exit "gate passes inside the lane" 0 "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --task T-02 --files "lib/features/home/home.dart,.ops/tasks/T-02.md"
check_fails "gate fails outside the lane" "outside the lane" "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --task T-02 --files "lib/features/other/other.dart,.ops/tasks/T-02.md"
check_fails "gate fails on a frozen path" "frozen paths were modified" "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --task T-02 --files "lib/app.dart,.ops/tasks/T-02.md"
check_fails "gate fails when the card is not updated" "was not updated in this PR" "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --task T-02 --files "lib/features/home/home.dart"
check_fails "gate fails without a task id" "no task id found" "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --files "lib/features/home/home.dart"
printf "Ops-Task: none\n" > "$WORK/body.txt"
check_exit "gate passes when the PR declares no task" 0 "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --pr-body-file "$WORK/body.txt" --files "docs/note.md"
printf "Ops-Task: T-02\n" > "$WORK/body2.txt"
check_exit "gate reads the task id from the PR body" 0 "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --pr-body-file "$WORK/body2.txt" --files "lib/features/home/home.dart,.ops/tasks/T-02.md"
check_fails "gate fails on an unknown task" "has no card" "$PY" "$SCRIPTS/ops_gate.py" --repo "$APP" --task T-99 --files "lib/features/home/home.dart"
check_exit "gate is inactive without cards" 0 "$PY" "$SCRIPTS/ops_gate.py" --repo "$WORK" --task T-02 --files "whatever.dart"

echo "== seat router (v2: anonymous seats) =="
cp "$ROOT/.skills/agent-orchestration/assets/seats.json" "$WORK/app/.ops/seats.json"
check_contains "router picks the first seat" "SEAT     : seatA" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "recording a failure routes around that seat immediately" "SEAT     : seatB" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02 --seat seatA --failure daily --record
check_contains "router skips the dead seat on the next call" "SEAT     : seatB" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router prints the paste prompt" "Ops-Task: T-02" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router prints the resume instruction" "RESUME" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router ignores --role for v2 (old callers keep working)" "SEAT     : seatB" "$PY" "$SCRIPTS/seat_route.py" --role worker --repo "$WORK/app" --task T-02
check_contains "router suggests the seat branch" "agent/seatB/T-02" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router prompt requires Engineering in Charge first" "engineer-in-charge/SKILL.md" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router prompt activates Flutter CI" "flutter-ci-engineering/SKILL.md" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router prompt activates Design" "design/SKILL.md" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router prompt activates Agent Orchestration" "agent-orchestration/SKILL.md" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02
check_contains "router prompt includes HTTP-only fallback" ".agent/HTTP_ONLY.md" "$PY" "$SCRIPTS/seat_route.py" --repo "$WORK/app" --task T-02

COOL="$WORK/cooldown"
mkdir -p "$COOL/.ops/tasks"
cp "$ROOT/.skills/agent-orchestration/assets/seats.json" "$COOL/.ops/seats.json"
printf "%s seat=seatA task=T-02 reason=daily\n" "$(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%SZ)" > "$COOL/.ops/SEAT_FAILURES.log"
printf "%s seat=seatA task=T-02 reason=timeout\n" "$(date -u -d '20 minutes ago' +%Y-%m-%dT%H:%M:%SZ)" >> "$COOL/.ops/SEAT_FAILURES.log"
check_contains "a short later failure cannot erase a daily cooldown" "SEAT     : seatB" "$PY" "$SCRIPTS/seat_route.py" --repo "$COOL" --task T-02
check_contains "explicit success clears older cooldowns" "SEAT     : seatA" "$PY" "$SCRIPTS/seat_route.py" --repo "$COOL" --task T-02 --seat seatA --clear
check_fails "record requires an explicit seat id" "--seat is required" "$PY" "$SCRIPTS/seat_route.py" --repo "$COOL" --task T-02 --record
check_fails "clear requires an explicit seat id" "--seat is required" "$PY" "$SCRIPTS/seat_route.py" --repo "$COOL" --task T-02 --clear

V1="$WORK/v1"; mkdir -p "$V1/.ops/tasks"
printf '{"version":1,"seats":{"alpha":{"tier":"A"},"beta":{"tier":"A"}},"roles":{"worker":{"chain":["alpha","beta"],"prompt":"Execute task {task}"}}}\n' > "$V1/.ops/seats.json"
check_contains "legacy v1 registry still routes by role" "SEAT     : alpha" "$PY" "$SCRIPTS/seat_route.py" --role worker --repo "$V1" --task T-02

COLD="$WORK/cold"
mkdir -p "$COLD/.ops/tasks"
cp "$ROOT/.skills/agent-orchestration/assets/seats.json" "$COLD/.ops/seats.json"
for s in seatA seatB seatC seatD seatE seatF seatG seatH seatI seatJ seatK seatL; do
  printf "%s seat=%s task=T-02 reason=daily\n" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$s" >> "$COLD/.ops/SEAT_FAILURES.log"
done
check_exit "router gives up when every seat is cooling" 3 "$PY" "$SCRIPTS/seat_route.py" --repo "$COLD" --task T-02

echo "== init =="
INIT="$WORK/init"
mkdir -p "$INIT"
check_exit "init_ops creates the layer" 0 "$PY" "$SCRIPTS/init_ops.py" --repo "$INIT" --project "Demo App"
check_exit "init_ops installs the optional caller and preserves existing files" 0 "$PY" "$SCRIPT_DIR/test_init_ops.py"
check_exit "PR task filter accepts only one exact task declaration" 0 "$PY" "$SCRIPT_DIR/test_ops_task_filter.py"
check_exit "caller conditions gate PRs and ledger runs by task/merge status" 0 "$PY" "$SCRIPT_DIR/test_ops_caller.py"
for f in .ops/README.md .ops/PLAN.md .ops/frozen.txt .ops/seats.json .ops/SEAT_FAILURES.log .ops/tasks/.gitkeep; do
  if [ -e "$INIT/$f" ]; then pass "init created $f"; else fail "init missed $f"; fi
done

rm -rf "$WORK"
echo ""
echo "ops self-test: $PASS passed, $FAIL failed"
[ "$FAIL" = "0" ]
