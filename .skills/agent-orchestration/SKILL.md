---
name: "agent-orchestration"
description: "Run several free AI agents on one Flutter/Android project without losing work when a seat dies. Use when the owner asks to split work across models (Sonnet, Qwen, MiniMax, Dola, Grok, Gemini, DeepSeek, Manus, Kimi), to give an agent a task, to decide who does what, when an agent runs out of credits mid-task, when the APK features do not fit together, or when the owner wants a queue of ready tasks instead of chat. Covers the seat roles, the .ops/ layer (PLAN, task cards, LEDGER), the lane and frozen-path gate, and the failover router that picks the next seat and prints the exact prompt."
---

# Agent Orchestration

Many seats, one bus, one judge, one router.

This skill is the coordination layer for a project where several AI agents (free accounts, different models,
possibly no git, possibly no MCP) work on the same repository. It is not a framework and it needs no runtime:
the repository is the bus, GitHub Actions is the judge, the owner is the router.

## 0. The 60-second start
1. `python3 .skills/agent-orchestration/scripts/ops_ledger.py --repo .` - read the READY table of the ledger.
   That table is the whole queue. Never reconstruct it from memory. In an app repository the file is `.ops/LEDGER.md`;
   the CI publishes a fresh copy on the `ops-ledger` branch (`https://raw.githubusercontent.com/<owner>/<repo>/ops-ledger/.ops/LEDGER.md`)
   because the default branch is protected and CI may not push to it.
2. `python3 .skills/agent-orchestration/scripts/seat_route.py --role worker --task T-07` - get the seat and the exact line to paste.
3. The seat works, opens a PR, and updates its card inside that PR.
4. CI checks the lane, the frozen paths and the card, then rebuilds the ledger.
5. The owner merges. The next READY row appears.

No `.ops/` yet? `python3 .skills/agent-orchestration/scripts/init_ops.py --repo . --project "Name"`.

## 1. The design in one line
> GitHub is the only bus, the CI is the only judge, the owner is a thin router, and every agent is stateless.

Agents never talk to each other. They exchange files inside one repository, and the owner pastes one line at a time.
That is what makes the system survive a dead session: the work lives in the repository, not in a chat.

## 2. The seats (roles)
Roles are defined by capability, not by model brand. A seat that cannot push cannot own a writing task.

| Role | Tier | Needs | Writes | Output |
|---|---|---|---|---|
| ARCHITECT | C | reading, long context | nothing | PLAN + task cards as text |
| WORKER | A | bash + git + http | its lane only | branch, PR, card update |
| REVIEWER | C | reading, a different model than the worker | nothing | APPROVE or REJECT with a reason |
| REGISTRAR | - | CI | the ledger only | LEDGER.md |
| OWNER | - | a phone | nothing | merges, decides identity and keys |

Tiers: **A** = bash + git + write (opens a PR) · **B** = HTTP + token (writes through the REST API) · **C** = read only
(the card is pasted into it). A seat without git is not broken - it is an architect or a reviewer.

The concrete mapping for this owner lives in `.ops/seats.json` (copy of `assets/seats.json`): which model plays which
role, the fallback chain, and whether the seat was ever measured. A seat that was never measured gets a probe task
first: create a branch, commit one file, open a PR.

## 3. The artifacts (`.ops/`)
| File | Writer | What it is |
|---|---|---|
| `PLAN.md` | architect | the wave, the task graph, the CI budget |
| `tasks/T-xx.md` | architect, then the owner of the task | the card = the prompt = the PR = the session |
| `LEDGER.md` | **CI only** | the queue: READY / IN PROGRESS / WAITING / BLOCKED / DONE. Published on the `ops-ledger` branch (the default branch is protected) |
| `seats.json` | owner | roles, chains, measured or not |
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
tier: A
seat: qwen4max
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
- **One card = one PR = at most two CI cycles = one free session.** Bigger work is split by the architect.
- **Lane**: the only files this task may write. Two parallel tasks need disjoint lanes, then they cannot conflict.
- **Frozen**: the spine and the contracts. A change to them is a separate card that owns them.
- **The card is updated in the same PR.** The PR that does not update its card fails the gate.
- **Idempotent**: the card starts with "reconstruct the state, act on the delta only". Re-running it after a death is safe.

## 5. The interruption protocol (the quota dies in the middle)
This is the normal case, not the exception. The design assumes the seat will die at the worst moment.

| Rule | How it is implemented |
|---|---|
| Small unit | one card = one PR = at most two CI cycles |
| Checkpoint | push a wip commit after each meaningful step; the branch is the checkpoint |
| The card is the memory | `resume_hint` + `state: in_progress` updated in the same PR |
| Any seat can take over | the card is model agnostic; paste it to another seat with the resume line |
| No credit is lost twice | the router skips a seat whose cooldown window is still open (daily 24 h, 429 30 min, timeout 15 min) |
| The owner never debugs a dead seat | `seat_route.py` prints the next seat and the exact line to paste |

When a seat dies:
```
python3 .skills/agent-orchestration/scripts/seat_route.py --role worker --task T-07 --seat qwen4max --failure daily --record
```
It prints the next seat, the prompt to paste, and the resume instruction. Then paste that prompt to the next seat.
The work is not redone: the new seat continues from the last pushed commit.

## 6. The coordination rules
- The repository is the bus. No agent talks to another agent directly.
- The ledger is the queue; the card is the instruction; the CI is the judge; the owner is the router.
- Never send "phase X". Send one task id.
- Never edit `LEDGER.md` by hand - CI writes it.
- Two writing tasks at a time, and only with disjoint lanes. The limit is the owner attention, not the models.
- A "done" is only true when the CI is green and the acceptance criteria are checked. The reviewer seat catches the false done.

## 7. The scripts
| Script | What it does |
|---|---|
| `scripts/ops_ledger.py --repo . [--write|--check|--json]` | computes the queue from the cards; `--write` regenerates the ledger, `--check` fails on a stale one |
| `scripts/ops_gate.py --repo . --base SHA --head SHA [--task T-07]` | the PR gate: task id, lane, frozen paths, card update, state word |
| `scripts/seat_route.py --role worker --task T-07 [--record]` | picks the next seat after a failure and prints the prompt to paste |
| `scripts/init_ops.py --repo . [--project Name]` | creates the `.ops/` layer in an app repository |
| `fixtures/ops/run_tests.sh` | the self-test of the whole layer (31 checks) |

## 8. The CI wiring (in the app repository)
```yaml
jobs:
  ops-gate:
    if: ${{ github.event_name == 'pull_request' }}
    uses: moamenessamseja-web/Flutter-Android-Build/.github/workflows/ops-gate.yml@v1.2.0
  ops-ledger:
    if: ${{ github.event_name == 'push' }}
    uses: moamenessamseja-web/Flutter-Android-Build/.github/workflows/ops-ledger.yml@v1.2.0
```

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

- **المقاعد**: معماري (DeepSeek/Gemini/Luna - قراءة فقط، يخطط ويكتب البطاقات)، عامل (Sonnet/Qwen/MiniMax/Dola -
  يكتب داخل الـ lane فقط)؛ ناقد (موديل مختلف، يوافق أو يرفض)؛ مسجل (CI، يولّد الـ LEDGER)؛ وأنت (توجّه وتدمج).
- **التنسيق**: مفيش محادثة بين الإجنتات. الملف هو_BUS: البطاقة = الطلب = الـ PR = الجلسة. الـ CI هو القاضي،
  وأنت الناقل.
- **الموت في النص**: البطاقة هي الذاكرة. المقعد اللي مات = رصيد ضاع، الشغل محفوظ في آخر commit.
  `seat_route.py` يختار المقعد اللي بعده ويطبع السطر اللي تلصقه بالظبط.
- **التوافق**: كل مهمة لها lane واحد، والمسارات المجمّدة (contracts + spine) ممنوع لمسها - والـ CI يرفض أي PR يخالف.

## Resources
`scripts/ops_common.py` (shared helpers) · `assets/seats.json` (the seat registry) · `templates/` (card, plan, frozen, readme) ·
`fixtures/ops/` (a fake app + the self-test) · gateway `docs/ORCHESTRATION.md` (the one-page version for the owner)