# Central agent gateway

Reusable engineering rules, skills and CI for all of the owner's repositories (mainly Flutter/Android).
**This folder holds instructions only.** Project state (`IMPLEMENTATION_STATE`, `HANDOFF`, `CHANGELOG`, ...) lives in each *target* repository's own `.agent/` folder, created from the templates below. Never put project state, tokens or app data here.

**No bash/git in your harness?** Follow `HTTP_ONLY.md` (this folder) for every git/shell step below; everything else (read the skills, inspect the target, branch + PR, report) is unchanged.

## The path every agent follows
1. **Get this repository** (public, no token needed): `git clone --depth 1 https://github.com/moamenessamseja-web/Flutter-Android-Build.git "${TMPDIR:-/tmp}/gateway"`. Below, `$GW` is that directory (Android/Termux has no `/tmp`; `$TMPDIR` is the writable temp dir). (Details and alternatives: `ACCESS.md`.)
2. **Read this file**, then `ACCESS.md` if you must push/open PRs/dispatch workflows.
3. **Read the Engineering in Charge skill first and fully:** `$GW/.skills/engineer-in-charge/SKILL.md` (then the references it points to, only as deep as the task needs). It defines how you work; do not re-derive its conclusions.
4. **Pick the matching skills** from the table below. For Flutter, read `flutter-ci-engineering`; activate Design only for product/UI work.
5. **Select and inspect the target app/repository** before changing anything. For a new app, agree with the owner on the repository/app name and the irreversible identity (`pubspec` package name, organization, resulting applicationId, and launcher label) before creating/building/installing it. Never infer an identity choice.
6. **Preserve the request:** copy the owner's idea and full brief verbatim into the target app's `.agent/BRIEF.md`; do not summarize, translate, or silently narrow it. Run the start gate: `bash $GW/.skills/engineer-in-charge/scripts/orient.sh <target-repo-dir>`. No app `.agent/` yet? Run `python3 $GW/.skills/engineer-in-charge/scripts/init_agent.py --project "<name>" --stack "Flutter/Android" --repo <target-repo-dir>` (copies templates without overwriting existing files), then populate the app's memory. This central gateway is **instructions only**; never create app memory/state here.
7. **Default is one agent with the target app's `.agent/` memory.** There is no required Ops card or `.ops/` setup. Only when the owner wants actual parallel task ownership / conflict reduction, explicitly opt in with `python3 $GW/.skills/agent-orchestration/scripts/init_ops.py --repo <target-repo-dir> --project "<name>"`. It preserves existing files and installs the optional caller if absent.
8. **Implement** in small verified steps on a feature branch (never on the default branch); test the change.
9. **Deliver** (full recipe in `RUN.md`): push branch -> open a Pull Request -> let the target's caller workflow run CI -> report PR link, built commit/run result, artifact name, and what is NOT verified. No card is needed for ordinary work.
   Stop gate before reporting: `python3 $GW/.skills/engineer-in-charge/scripts/stop_gate.py` (run inside the target repo) must print `HANDOFF OK`.

## Skills and when to activate each
| Skill (folder under `.skills/`) | Activate when | Entry file |
|---|---|---|
| `engineer-in-charge` | **Always, at the start of any task** on any code project; also when work loops, is unverified, or "looks done but doesn't work". | `SKILL.md` |
| `flutter-ci-engineering` | Flutter/Android work where builds happen on GitHub Actions (no local SDK): APK builds, CI failures, black-screen/dependency drift, handoff/state files. | `SKILL.md` |
| `design` | Product discovery, information architecture, visual hierarchy/language, component composition, UX flows/states, design critique, and Flutter UI implementation. | `SKILL.md` -> `DESIGN.md` -> task-relevant `references/` and `templates/` |
| `agent-orchestration` | Only when the owner opts into parallel agents to reduce conflicts or coordinate handoffs: task queue, ownership lanes, gate and failover. It is not a prerequisite for single-agent work. | `SKILL.md` |

Notes on `flutter-ci-engineering`: its `references/manager-assistant.md` contains facts about one specific project (`manager-assistant-ready`); use it only for that repository. It uses the shared scripts in `engineer-in-charge/scripts/` (`gh_ci.sh`, gates). It assumes a caller workflow named `build-apk.yml` (see README "Connect another Flutter repository"). Read build results with `gh_ci.sh result <branch>`; the central workflow publishes annotations and artifacts, not releases.

## Where things are
| What | Path |
|---|---|
| `.agent/` file templates (single source of truth) | `.skills/engineer-in-charge/assets/agent-templates/` |
| Start/stop gates, audit, loop guard, CI helper | `.skills/engineer-in-charge/scripts/` and `.skills/flutter-ci-engineering/scripts/` |
| Reusable Flutter Android build | `.github/workflows/flutter-android-build.yml` |
| Ops contract gate + execution ledger (reusable) | `.github/workflows/ops-gate.yml`, `.github/workflows/ops-ledger.yml` |
| Workflow self-test (builds `fixtures/smoke_app`) | `.github/workflows/smoke-test.yml` |
| Snippet to put in a target repo so agents find this gateway | `.agent/TARGET_REPO_AGENTS.md` |
| Idea -> new repo -> green build -> report (the recipe) | `.agent/RUN.md` |
| Same, for harnesses with no bash/git (GitHub REST API only) | `.agent/HTTP_ONLY.md` |
| Multi-seat orchestration: seats, task cards, ledger, contract gate, failover router | `.skills/agent-orchestration/` |
| Owner-facing version of the orchestration protocol (Arabic + English) | `docs/ORCHESTRATION.md` |
| Ready caller workflow to copy into an app repo | `.agent/templates/build-apk.yml` |
| Template repository for new apps | https://github.com/moamenessamseja-web/Flutter-App-Template |
| Authentication and access | `.agent/ACCESS.md` |
| Where the gateway stands, how it came to be, what is left (for a maintainer / new conversation) | `docs/STATUS.md`, `docs/JOURNEY.md`, `docs/BACKLOG.md` |
| Sandbox facts, tool setup, pure-Dart tests without Flutter | `.skills/engineer-in-charge/references/harness-tools.md` §8, `scripts/setup_sandbox.sh`, `scripts/pure_dart_tests.py` |
| Human manual | `README.md` |

The templates are deliberately not copied into this folder: `init_agent.py` reads them from the skill, and a second copy would drift.

## Non-negotiables (from the skills)
Never claim verification that did not happen (read < sanity < CI green < artifact inspected < owner's device) · secrets never in files, URLs, logs or commits · one concern per commit, work on branches, never force-push the default branch · reuse before rebuild · decide routine technical questions yourself and report; ask the owner only for product, identity or irreversible decisions.
