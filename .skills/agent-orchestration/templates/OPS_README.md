# .ops - the execution layer of this repository

This folder is the coordination layer for several agents working on the same app.
There is no chat between the agents: **the repository is the bus**, the CI is the judge, and the owner is the router.

## What is inside
| File | Who writes it | What it is |
|---|---|---|
| `PLAN.md` | the architect seat | the wave plan and the task graph |
| `tasks/T-xx.md` | the architect seat | one card = one task = one PR = one free agent session |
| `LEDGER.md` | **CI only** | the current queue: READY / IN PROGRESS / WAITING / BLOCKED / DONE. The CI publishes it on the `ops-ledger` branch, because the default branch is protected |
| `seats.json` | the owner | which model plays which role and who takes over when a seat dies |
| `frozen.txt` | the owner | paths that no task may touch (the spine and the contracts) |
| `SEAT_FAILURES.log` | the router | which seat died, when and why (it drives the failover) |

## The loop (from the phone)
1. Open `LEDGER.md` and read the READY table. The CI publishes a fresh copy on the `ops-ledger` branch:
   `https://raw.githubusercontent.com/<owner>/<repo>/ops-ledger/.ops/LEDGER.md` (one saved link).
2. Pick the first task, run the seat router, and paste one line into that model:
   `python3 <gateway>/.skills/agent-orchestration/scripts/seat_route.py --role worker --task T-07`
3. The seat works only inside its lane, pushes a branch, opens a PR and updates its card in that PR.
4. CI checks the lane, the frozen paths and the card, then rebuilds the ledger.
5. You merge with one tap. The next READY task appears.

## When a seat dies in the middle of a task
The card holds the resume point, so the work is not lost - only the session is.
```
python3 <gateway>/.skills/agent-orchestration/scripts/seat_route.py --role worker --task T-07 --seat qwen4max --failure daily --record
```
It skips the dead seat, prints the next seat and the exact line to paste, and the resume instruction.

## Rules that keep the app consistent
- One card = one PR = at most two CI cycles. Bigger work is split by the architect.
- Lanes of parallel tasks must not overlap; the CI gate fails a PR that touches a file outside the lane.
- Frozen paths and contracts are not touched by a task; changing them is a separate card.
- Nobody merges: the CI is green and the acceptance criteria are checked first.
- A card is never written by two agents at the same time; each agent owns one card file.