---
name: "agent-orchestration"
description: "Run several free AI agents on one Flutter/Android project without losing work when a seat dies. Use when the owner asks to split work across multiple anonymous models, to give an agent a task, when an agent runs out of credits mid-task, or when the owner wants a queue of ready tasks instead of chat. Covers the anonymous seats, the .ops/ layer (PLAN, task cards, LEDGER), the lane and frozen-path gate, and the failover router."
---

# Agent Orchestration

Many seats, one bus, one judge, one router.

This skill is the coordination layer for a project where several anonymous seats work on the same repository.
It is not a framework and it needs no runtime: the repository is the bus, GitHub Actions is the judge,
and the owner is the router.

## 0. Opt in only when coordination is needed
This skill is for a project where the owner wants actual parallel task ownership, reduced file conflicts, or durable handoff between seats. The default is one agent using the app's `.agent/` memory, feature branches, PRs and CI. Ordinary work needs no `.ops/`, task card, ledger, or Ops workflow; do not run this protocol just because the skill exists.

When the owner explicitly opts in, initialize the layer in the target app repository:
`python3 .skills/agent-orchestration/scripts/init_ops.py --repo . --project "Name"`
The initializer creates missing `.ops/` files, copies the optional caller from the gateway's `.agent/templates/ops.yml`, and installs the task-filter helper at `.github/scripts/ops_task_filter.py`; it never replaces existing files. The caller checks out the app repository and runs that local helper, so it does not depend on the helper existing in a released gateway tag. Review any existing caller or helper separately because they are intentionally left untouched.

Only after initialization, the 60-second start is:
1. `python3 .skills/agent-orchestration/scripts/ops_ledger.py --repo .` - read the READY table of the ledger.
   That table is the whole queue. Never reconstruct it from memory. In an app repository the file is `.ops/LEDGER.md`;
   the CI publishes a fresh copy on the `ops-ledger` branch (`https://raw.githubusercontent.com/<owner>/<repo>/ops-ledger/.ops/LEDGER.md`)
   because the default branch is protected and CI may not push to it.
2. `python3 .skills/agent-orchestration/scripts/seat_route.py --task T-07` - get the next seat and the exact line to paste.
3. The seat works, opens a PR, and updates its card inside that PR.
4. CI checks the lane, the frozen paths and the card, then rebuilds the ledger.
5. The owner merges. The next READY row appears.

No `.ops/` yet? Confirm the owner's opt-in, then run the explicit initialization command above.

## 1. The design in one line
> GitHub is the only bus, the CI is the only judge, the owner is a thin router, and every agent is stateless.

Agents never talk to each other. They exchange files inside one repository, and the owner pastes one line at a time.
That is what makes the system survive a dead session: the work lives in the repository, not in a chat.

## 2. The seats
The seats are anonymous: seatA, seatB, seatC, ..., seatL.
No model names, no capabilities, no tiers, no roles. The owner keeps the seat-to-model mapping outside the repository; `assets/seats.json` is the canonical anonymous registry and its `.ops/seats.json` copies in the template and Control Room must remain identical. The Control Room's local `SeatRegistry.seatIds` must match the same order. The registry order is failover priority, not a capability ranking.
A seat that was never measured gets a probe task first: create a branch, commit one file, open a PR. The router does not infer or persist probe status; the owner must confirm the probe result before treating that seat as qualified.

## 3. The artifacts (`.ops/`)
| File | Writer | What it is |
|---|---|---|
| `PLAN.md` | owner | the wave, the task graph, the CI budget |
| `tasks/T-xx.md` | owner | the card = the prompt = the PR = the session |
| `LEDGER.md` | **CI only** | the queue: READY / IN PROGRESS / WAITING / BLOCKED / DONE. Published on the `ops-ledger` branch (the default branch is protected) |
| `seats.json` | owner | anonymous seat IDs in failover order |
| `frozen.txt` | owner | the spine and the contracts no task may touch |
| `SEAT_FAILURES.log` | the router | who died, when, why - it drives the failover |

Two writers never touch the same file: each agent owns one card, the CI owns the ledger.

## 4. The card is the prompt
The card holds the whole instruction for a task, so nobody rewrites a prompt and nobody argues about the scope.

```
---
id: T-07
title: Home list screen
phase: v1
depends_on: [T-05]
seat: seatA
lane:
  - lib/features/home/**
frozen: []
state: todo            # todo | ready | in_progress | blocked | done | abandoned
pr: ""
head_sha: ""
ci: ""
evidence: ""
resume_hint: ""        # where the seat stopped - the resume point of a dead session
updated: 2026-12-04
---
```

Body: Goal · Scope · Files you OWN · DO NOT TOUCH · Acceptance (verifiable, with the verification ladder) · Steps ·
Resume protocol · Report format (Arabic).

Rules the card enforces:
- **One card = one PR = at most two CI cycles = one free session.** Split larger work into smaller cards.
- **Lane**: the only files this task may write. Two parallel tasks need disjoint lanes, then they cannot conflict.
- **Frozen**: the spine and the contracts. A change to them is a separate card that owns them.
- **The card is updated in the same PR.** A PR that does not update its card fails the gate.
- **Idempotent**: the card starts with "reconstruct the state, act on the delta only". Re-running it after a death is safe.

## 5. The interruption protocol (the quota dies in the middle)
This is the normal case, not the exception. The design assumes the seat will die at the worst moment.

| Rule | How it is implemented |
|---|---|
| Small unit | one card = one PR = at most two CI cycles |
| Checkpoint | push a wip commit after each meaningful step; the branch is the checkpoint |
| The card is the memory | `resume_hint` + `state: in_progress` updated in the same PR |
| Any seat can take over | the card is model agnostic; paste it to another seat with the resume line |
| No credit is lost twice | the router uses the longest active cooldown (daily 24 h, 429 30 min, timeout/5xx/unknown 15 min); a later short failure cannot erase a daily limit |
| The owner never debugs a dead seat | `seat_route.py` records a failure and routes around it immediately; `--clear` records an explicit owner-confirmed success |

When a seat dies:
```
python3 .skills/agent-orchestration/scripts/seat_route.py --task T-07 --seat seatA --failure daily --record
```
It records the failure, skips that seat in the same invocation, and prints the next seat, the prompt to paste, and the resume instruction. After an owner-confirmed successful probe/use, run `--clear --seat <id>` to clear older cooldowns. The router does not infer provider health, credits or probe qualification.
The work is not redone: the new seat continues from the last pushed commit.

## 6. The coordination rules
- The repository is the bus. No agent talks to another agent directly.
- The ledger is the queue; the card is the instruction; the CI is the judge; the owner coordinates the sequence.
- Never send "phase X". Send one task id.
- Never edit `LEDGER.md` by hand - CI writes it.
- Two tasks that modify files may run at a time, and only with disjoint lanes.
- A task is done only when the CI is green and the acceptance criteria are checked.

## 7. The scripts
| Script | What it does |
|---|---|
| `scripts/ops_ledger.py --repo . [--write|--check|--json]` | computes the queue from the cards; `--write` regenerates the ledger, `--check` fails on a stale one |
| `scripts/ops_gate.py --repo . --base SHA --head SHA [--task T-07]` | the PR gate: task id, lane, frozen paths, card update, state word |
| `scripts/seat_route.py --task T-07 [--record]` | picks the next seat after a failure and prints the prompt to paste |
| `scripts/init_ops.py --repo . [--project Name]` | creates the `.ops/` layer in an app repository |
| `scripts/ops_task_filter.py --event EVENT.json --output GITHUB_OUTPUT` | emits a task id only for one valid standalone Ops-Task line in a PR body |
| `fixtures/ops/run_tests.sh` | local self-test of the whole layer (46 checks) |

## 8. The CI wiring (opt-in caller in the app repository)
`init_ops.py` copies `.agent/templates/ops.yml` to `.github/workflows/ops.yml` and the filter to `.github/scripts/ops_task_filter.py` only when those paths do not already exist. The caller uses the checked-out local helper; keep the reusable workflow `uses:` refs and `gateway_ref` inputs pinned together at `v1.3.1` (or the same later release tag). The task-filter job accepts exactly one standalone `Ops-Task: T-xx` line; the PR gate runs only for that valid marker. The ledger is regenerated automatically only when a marked PR is merged. A manual `workflow_dispatch` remains available. A regular single-agent PR without the marker runs neither Ops reusable workflow.

The `uses:` ref and the `gateway_ref` input move together, and both pin the same released gateway tag.

**The default branch of the owner repositories is protected**: a CI push to `main` is rejected by GitHub with `GH006`. The ledger is
therefore published on its own branch (`ops-ledger`) - one commit per run, never force-pushed - and shown in the run summary.
The cards stay the source of truth; the ledger branch holds a generated copy.

## 9. What never happens
- A seat merges. The owner merges.
- A "phase" is sent to an agent.
- Two agents write the same file.
- A feature is merged on a red build.
- An agent rewrites the plan instead of reading the card.
- The ledger is edited by a human.
- CI pushes to the default branch (it is protected: `GH006`). The ledger goes to its own branch.

## 10. Owner summary (Arabic)

- **المقاعد**: معرّفات مجهولة من `seatA` إلى `seatL`. ترتيب السجل هو ترتيب الانتقال عند تعذّر أحد المقاعد.
- **التنسيق**: مفيش محادثة بين الإجنتات. الملف هو_BUS: البطاقة = الطلب = الـ PR = الجلسة. الـ CI هو القاضي،
  وأنت الناقل.
- **الموت في النص**: البطاقة هي الذاكرة. المقعد اللي مات = رصيد ضاع، الشغل محفوظ في آخر commit.
  `seat_route.py` يختار المقعد اللي بعده ويطبع السطر اللي تلصقه بالظبط.
- **حدود التعديل**: كل مهمة لها lane واحد، والمسارات المجمّدة (contracts + spine) ممنوع لمسها - والـ CI يرفض أي PR يخالف.

## Resources
`scripts/ops_common.py` (shared helpers) · `assets/seats.json` (the seat registry) · `templates/` (card, plan, frozen, readme) ·
`fixtures/ops/` (a fake app + the self-test) · gateway `docs/ORCHESTRATION.md` (the one-page version for the owner)
