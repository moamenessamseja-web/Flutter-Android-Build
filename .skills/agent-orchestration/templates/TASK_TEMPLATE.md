---
id: T-00
title: <one line, imperative>
phase: <wave>
depends_on: []
tier: A
seat: <seat id or "any">
lane:
  - <the only files this task may write>
frozen: []
state: todo
pr: ""
head_sha: ""
ci: ""
evidence: ""
resume_hint: ""
updated: <YYYY-MM-DD>
---

# <title>

## Goal
One sentence. What must exist at the end that did not exist before.

## Scope
- Do:
- Do not:

## Files you OWN
- `<path glob>`

## DO NOT TOUCH
- The frozen paths in `.ops/frozen.txt`
- Files owned by another lane

## Acceptance (verifiable)
1. <criterion> - checked by: <command, test, or CI job>
2. <criterion> - checked by: <command, test, or CI job>

Verification ladder: read < sanity < CI green < artifact inspected < owner device.
This task is "done" at the level: <CI green / artifact inspected / owner device>.

## Steps
1. 
2. 

## Resume protocol
This card is the memory. If the session dies: reconstruct the state, act on the delta only,
continue from the last pushed commit, do not redo the DONE parts, and write a correct
`resume_hint` before the session ends.

## Report format (Arabic)
`<what changed> - SHA: <sha> - PR: <number> - CI: <green/red + run> - level: <verification level> - not verified: <what>`