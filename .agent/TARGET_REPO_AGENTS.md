# Copy this into the root of a target repository as AGENTS.md

(Most coding agents read `AGENTS.md` automatically. The owner can add it once per repository.)

---
# Agent instructions

**Language policy:** human-facing files (README.ar.md, `.ops/PLAN.md`, `.ops/README.md`, task-card prose, any new non-technical file) are written in **Arabic** — read `LANGUAGE_POLICY.md`. Technical files stay English.

Before any work in this repository, use the central engineering gateway:
1. `git clone --depth 1 https://github.com/moamenessamseja-web/Flutter-Android-Build.git "${TMPDIR:-/tmp}/gateway"`
2. Read `$GW/.agent/README.md` and follow it (it points to the Engineering in Charge skill, which you must read first), then `$GW/.agent/RUN.md` for the delivery recipe.
3. This repository's own memory is in `.agent/` (create it with the gateway's `init_agent.py` if missing). Read it after the gateway.
4. Never assume this project has the same architecture as another one; inspect it first.
5. For a new app, agree with the owner on the repository/app name and package identity (`pubspec` name, organization/applicationId, launcher label) before building or installing. Put the owner's idea and brief verbatim in the app's `.agent/BRIEF.md`.

## If your harness has no bash/git
If your harness has no bash/git, follow `.agent/HTTP_ONLY.md` instead.
No git? Fetch the gateway files directly (no token, public repo):
`https://raw.githubusercontent.com/moamenessamseja-web/Flutter-Android-Build/main/<path>`
Start with `.agent/README.md`, then `.agent/ACCESS.md`, then `.agent/HTTP_ONLY.md`.
You cannot run the gate scripts in that mode; HTTP_ONLY.md defines the API equivalents.

## Facts to respect in every target repository
- `.github/workflows/build-apk.yml` calls the gateway's reusable workflow. Keep the Flutter version pinned.
- Commit `pubspec.lock` if it exists (the pub cache key uses its hash). If it does not exist yet: dispatch the repo's `Lockfile` dispatcher on the feature branch, or pin exact versions from the `Resolved dependencies` annotation of a green build.
- The applicationId is fixed by the pubspec `name` (+ `--org`). Decide it BEFORE the first APK is installed on the owner's phone; it cannot change afterwards without uninstalling.
- Work on `agent/<task>`, open a PR with the agent's own PAT (a PR opened with `GITHUB_TOKEN` does not start CI). Merge to `main` only after the owner device-tested.
- Normal work is single-agent with this app's `.agent/` memory; no Ops card or `.ops/` is required. Only opt in for actual parallel task ownership/conflict reduction, by explicitly running `python3 .skills/agent-orchestration/scripts/init_ops.py --repo . --project "Name"` (see the gateway README/RUN recipe). Existing files are preserved.
---
