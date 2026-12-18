# Flutter-Android-Build — central engineering gateway

[العربية](README.ar.md) · Human-facing files in this ecosystem are Arabic (`LANGUAGE_POLICY.md`).

## 1. What this repository is
One place that holds everything reusable for building Flutter/Android apps from a phone with free GitHub features and AI coding agents:

- a **reusable GitHub Actions workflow** that builds an Android APK (`.github/workflows/flutter-android-build.yml`);
- two more **reusable workflows** for apps that run several agents at once: `ops-gate.yml` (the task contract on a pull request) and `ops-ledger.yml` (the execution queue);
- four **skills** for agents (`.skills/`): Engineering in Charge, Flutter CI, Design, Agent Orchestration;
- the **agent entry point** (`AGENTS.md` -> `.agent/`) that tells any agent how to use the above on any repository.

It contains no application code and no project state.

## 2. Why it exists
So the human never has to re-explain the engineering rules, rebuild a CI pipeline, or copy agent instructions into every app. Each app repository keeps only a ~15-line caller workflow; everything else is maintained once, here.

## 3. Directory structure
```
AGENTS.md                         entry point read by most coding agents -> points to .agent/README.md
.agent/
  README.md                       the path every agent follows + when to use which skill
  ACCESS.md                       how to fetch the gateway; agent auth vs repo access vs workflow permissions
  TARGET_REPO_AGENTS.md           snippet to copy into a target repo as its AGENTS.md
  RUN.md                          the recipe: idea -> new repo from the template -> green build -> report
  HTTP_ONLY.md                    the same recipe for harnesses with no bash/git (GitHub REST API only)
  templates/build-apk.yml         ready build caller workflow for an app repository
  templates/ops.yml               optional Ops caller; copied only by explicit init_ops
docs/
  STATUS.md                       where the gateway stands, how to start in a new conversation (read first when maintaining)
  JOURNEY.md                      how it came to be: stages, decisions, mistakes
  BACKLOG.md                      what is left, in priority order
  ORCHESTRATION.md                the multi-seat protocol for the owner (Arabic first): anonymous seats, coordination, what happens when a seat dies
.skills/
  engineer-in-charge/             method, start/stop gates, scripts (gh_ci.sh, pure_dart_tests.py, setup_sandbox.sh ...), the .agent/ templates (assets/agent-templates/), references/harness-tools.md (incl. measured sandbox facts)
  flutter-ci-engineering/         Flutter + GitHub Actions workflow, CI scripts, lessons
  design/                         product design skill, references/templates + DESIGN.md (shared Flutter/Android baseline)
  agent-orchestration/            several agents on one project: the seat registry, the task cards, the ledger, the contract gate, the failover router
.github/workflows/
  flutter-android-build.yml       THE reusable workflow (workflow_call)
  method-check.yml                reusable PR check: .agent/ memory audit + handoff docs updated in the PR
  smoke-test.yml                  self-test: builds fixtures/smoke_app through the reusable workflow
  ops-gate.yml                    reusable PR check: the task contract (a task id, a lane, no frozen path, the card updated)
  ops-ledger.yml                  reusable workflow: regenerates the execution queue and publishes it on the ops-ledger branch
  ops-selftest.yml                self-test: runs the ops layer (46 local checks at this change) on every PR that touches it
fixtures/smoke_app/               minimal Flutter app (no android/ folder) used only by the smoke test
fixtures/ops/                     a fake app with task cards, plus the self-test of the ops layer
tools/copy_signing_secrets.py      gives a new app the owner's permanent release key (normal path, section 7b)
tools/set_signing_secrets.py       same, from the .p12 backup file
tools/create_release_keystore.py   creates a separate key when an app deliberately needs its own
```

## 4. The four skills
| Skill | Use it for | Start with |
|---|---|---|
| `engineer-in-charge` | Always first. How to orient in a repo, work in small verified steps, report honestly, stop loops. Holds the ten `.agent/` templates and the start/stop-gate scripts. | `.skills/engineer-in-charge/SKILL.md` |
| `flutter-ci-engineering` | Flutter/Android built only on GitHub Actions: CI loop, APK comparison, dependency-drift diagnosis, lessons L1-L18. | `.skills/flutter-ci-engineering/SKILL.md` |
| `design` | Product discovery, information architecture, visual hierarchy/language, composition, UX states, critique, and Flutter implementation. | `.skills/design/SKILL.md` -> `DESIGN.md` -> task-relevant references/templates |
| `agent-orchestration` | Only when the owner wants real parallel task ownership or conflict reduction: anonymous seats, task queue, ownership lanes, gate and failover. It is not required for the normal single-agent workflow. | `.skills/agent-orchestration/SKILL.md` |

The skills were extracted from the uploaded archives without content changes. Differences from what was uploaded, and why:
- The archives are named `engineer-in-charge` and `flutter-ci-engineering`; those real names are used for the folders.
- The uploaded design guide remains unchanged at `.skills/design/DESIGN.md`. The skill now adds a product-to-implementation workflow plus task-specific references and templates; it defines a method, not a universal app theme.
- The two zip files were removed after extraction (they remain in Git history).
- `flutter-ci-engineering/references/manager-assistant.md` describes one specific project; it is kept as supplied and marked as project-specific in `.agent/README.md`.
- Changes to the supplied skills, each with its reason (false signals found by review, then verified):
  - `gh_ci.sh` `wait` took the newest run of the branch, so after a new push it could report the *previous* commit's green result; it now waits for the run of `$EXPECT_SHA`/`HEAD`. New `result` command reads the annotations this pipeline actually produces.
  - Duplicate scripts removed from `flutter-ci-engineering/scripts/` (`gh_ci.sh`, `clean_log.py`: identical copies; `session_start.sh`, `handoff_check.py`: older versions of `orient.sh`, `stop_gate.py`). The single copies live in `engineer-in-charge/scripts/`; `flutter-ci-engineering/SKILL.md`, its `lessons.md` and `engineer-in-charge` docs now point there.
  - `flutter-ci-engineering/SKILL.md` described reading failures from `debug-<run>` release assets and `gh_ci.sh notes build-<n>`; the central workflow publishes annotations and artifacts instead, so those instructions now describe `gh_ci.sh result` (the release-based commands are kept and labelled legacy).
- `engineer-in-charge/references/harness-tools.md` got a new section 7, "Minimum capability contract", at the owner's request (what any harness needs, and one row per harness); sections 1-6 are unchanged.

## 5. How an agent enters and navigates
`AGENTS.md` -> `.agent/README.md` -> Engineering in Charge first -> matching skills -> owner-approved app/repository identity -> target app's `.agent/` memory with the owner's complete idea/brief copied verbatim -> feature branch -> implement/test -> PR -> CI -> report. The default is one agent: no Ops card or `.ops/` setup is needed. The agent retrieves the gateway with `git clone --depth 1 https://github.com/moamenessamseja-web/Flutter-Android-Build.git /tmp/gateway` (public repo, no token). GitHub Actions does **not** hand skills to an agent; the clone is the mechanism. To make agents find the gateway automatically, put `.agent/TARGET_REPO_AGENTS.md` in each target repo as `AGENTS.md`. This gateway remains instructions-only; app state belongs only in that app's `.agent/`.

**No bash or git?** An agent that only has an HTTP tool follows `.agent/HTTP_ONLY.md`: it reads the gateway files through `raw.githubusercontent.com` and does clone/commit/push/PR/build/report through the GitHub REST API. `.agent/HTTP_ONLY.md` is also copied into every app created from the template, which is where the target repo's `AGENTS.md` sends such an agent.

Example task from a phone: *"In repo X add a dark-mode toggle to settings."* The agent preserves the request verbatim, clones the gateway, reads Engineering in Charge and Flutter CI, orients in X, reads X's `.agent/`, activates Design for this UI task, implements/tests on a feature branch, opens a PR, waits for CI, then reports the PR/build/artifact and what remains unverified. No Ops card is involved unless the owner explicitly chooses coordinated parallel work.

## 6. Connect another Flutter repository
**New apps:** agree with the owner on the repository/app name and package identity (the package name and organization determine the applicationId, which is fixed after first install), then create from the public template [Flutter-App-Template](https://github.com/moamenessamseja-web/Flutter-App-Template). Put the complete idea/brief in the new app's `.agent/BRIEF.md` verbatim, initialize the app's own `.agent/` memory, and follow `.agent/RUN.md` through feature branch, PR, CI, and report. The gateway repository itself stays instructions-only. **Existing apps:**
1. Make sure this repository's workflow is usable: it is public, so nothing to enable. (If it becomes private: *Settings -> Actions -> General -> Access* -> allow access from your other repositories.)
2. In the app repository add `.github/workflows/build-apk.yml` as an unchanged copy of the ready file `.agent/templates/build-apk.yml` (section 7). The name `build-apk.yml` matters: `engineer-in-charge/scripts/gh_ci.sh push-run` dispatches that file by default.
3. Commit `pubspec.lock` (the pub cache key uses its hash).
4. Optional: copy the block of `.agent/TARGET_REPO_AGENTS.md` (between the `---` lines) into the repo as `AGENTS.md`, and `.agent/HTTP_ONLY.md` to the repo's `.agent/HTTP_ONLY.md` (the `AGENTS.md` block refers to it).

### 6a. Optional multi-agent Ops setup
Ops is not part of routine app setup. Use it only after the owner decides that actual parallel tasks, ownership lanes, or handoff tracking are needed. From the target app repository, explicitly run `python3 .skills/agent-orchestration/scripts/init_ops.py --repo . --project "Name"` (after obtaining the gateway scripts). It creates `.ops/` and copies `.agent/templates/ops.yml` to `.github/workflows/ops.yml` only when those files do not already exist; existing files are never replaced. The caller's gate runs only for a PR with one valid `Ops-Task: T-xx` line, and the ledger runs automatically only when a marked PR is merged; manual `workflow_dispatch` remains available. Do not create a card for a normal single-agent PR.

## 7. Caller workflow
The ready file is [`.agent/templates/build-apk.yml`](.agent/templates/build-apk.yml); copy it unchanged (it is the single source, this README does not repeat its content). It triggers on pull requests, pushes to `main` and manual dispatch, pins `flutter_version: "3.47.9"`, builds `release`, passes `--org com.moamen` to the scaffold, and passes the four private release-signing secrets to the reusable workflow. Secrets are provisioned per app repository. Fetch it with, for example:
```bash
curl -fsSL https://raw.githubusercontent.com/moamenessamseja-web/Flutter-Android-Build/main/.agent/templates/build-apk.yml -o .github/workflows/build-apk.yml
```
The app repositories created from `Flutter-App-Template` already contain the same file; when the ready file changes, update the template's copy too.

The optional ops caller (`.agent/templates/ops.yml`, copied as `.github/workflows/ops.yml` by `init_ops.py`) pins `@v1.3.1` today. Its two `uses:` refs and both `gateway_ref` inputs stay aligned. The existing build caller pin remains unchanged.

The **build** caller pins an exact reusable-workflow commit SHA (see the ready file) so the tested code cannot drift; do not use `@main` for production apps. The separate method-check caller remains pinned to `v1.1.1`. Apps that still pin `v1.0.0`/`v1.1.1` keep the old behaviour (split or fat APK with the old file names and the old debug-key flow) until their owner moves the pin.

**Upgrade process:** change the gateway on a branch -> `Smoke test` green on that PR -> merge -> new tag (e.g. `v1.0.1`) -> update the ref in ONE app first (its `build-apk.yml`: both `uses:` lines and `gateway_ref`), build it -> if green, update the other apps and `.agent/templates/build-apk.yml` (and the template repository's copy). The same chain applies to the ops caller (`ops.yml`: the `uses:` ref **and** the `gateway_ref` input).

All inputs (defaults in brackets):

| Input | Meaning |
|---|---|
| `flutter_version` [""] | Exact Flutter version; empty = newest release of the channel |
| `flutter_channel` [stable] | stable / beta / main |
| `java_version` [17] | Temurin JDK for Gradle |
| `build_mode` [release] | release / debug / profile |
| `working_directory` [.] | Folder with `pubspec.yaml` (monorepos) |
| `android_scaffold` [auto] | auto = run `flutter create --platforms=android` only if `android/` is missing; never = fail instead |
| `scaffold_args` [""] | Extra `flutter create` args, e.g. `--org com.example` |
| `pre_build_command` [""] | Shell command after `pub get`/scaffold and before analyze/test/build (e.g. `bash tool/ci_inject_android.sh` for repos that inject native changes into a generated `android/`) |
| `run_analyze` [true], `analyze_args` [--no-fatal-infos] | Analyzer step; warnings and errors fail, infos do not |
| `run_tests` [true] | `flutter test`; skipped if there is no `test/` directory |
| `build_args` [""] | Extra `flutter build apk` args, e.g. `--dart-define=ENV=prod`. The gateway sets `--build-number` itself (your number + 2000, see 7b) |
| `channel` [client] | `client` = the app your users get. `test` = a separate copy that installs next to it (applicationId + `.dev`, launcher label + ` (تجربة)`) |
| `apk_name` [""] | Base name of the APK file (default: the pubspec name, `_` -> `-`) |
| `artifact_name` [android-apk], `artifact_retention_days` [14] | APK artifact |
| `fixed_debug_keystore` [false] | Opt in to the old shared public Debug key for legacy compatibility only; never for publishing (see section 7a) |
| `report_dependencies` [true] | Print the resolved direct dependencies and platform implementations with versions (annotation `Resolved dependencies` + run summary), so exact versions can be pinned without a committed `pubspec.lock`. Informational: never fails the build |
| `gradle_cache_read_only` [false] | See caching |
| `timeout_minutes` [30] | Job timeout |

Outputs: `artifact_name`, `flutter_version` (version actually used), `signer_sha256` (fingerprint of the signing certificate).

`pubspec.yaml`'s `name` must be lowercase snake_case (e.g. `my_app`); the build stops early with a clear error otherwise, because the applicationId is derived from it.

**Output: one FAT APK** containing `arm64-v8a` (64-bit phones) and `armeabi-v7a` (32-bit phones), named `<app>-build-<N>.apk` (for example `manager-assistant-build-170.apk`; the test channel adds `-test`, debug/profile builds add `-debug`/`-profile`). `x86`/`x86_64` are left out on purpose and excluded from the packaging, because they only serve emulators and rare Intel devices and add about a third to the size. The libraries inside are read from the finished file and the build fails if they differ from the two ARM ABIs. Very old phones are limited by the Android version, not by the CPU: the run summary shows the minimum Android API of the APK.

Every run also publishes an `APK ready` annotation and summary with the commit, channel, package name (applicationId), versionCode, native libraries, minimum Android API, size, APK SHA-256 and signing fingerprint. The annotation is readable through the API (`check-runs/<job>/annotations`), no artifact download needed.

`flutter create` is run with `--project-name` taken from `pubspec.yaml`, because it would otherwise use the checkout directory (the repository name, which can contain hyphens that are not valid in a Dart package name). The generated `analysis_options.yaml` is discarded when the app has none of its own.

Release-mode builds require a private keystore and a pinned certificate on non-PR events. A PR without configured secrets may build with the runner's debug key for CI only; that APK is explicitly not a release update.

### 7a. Signing
By default, debug/PR fallback APKs use the runner's generated debug key. The old fixed public Debug key is now opt-in only (`fixed_debug_keystore: true`) for legacy callers and smoke tests; the app template explicitly sets it to `false` so new app builds no longer use the old signer. (alias `androiddebugkey`, password `android`, certificate SHA-256 `136966601854d1bd1397841d7d5ef10f1145bd8ac71c49f8ac6812857f136233`). Without it each CI run generates a random debug key and Android refuses to install a build over the previous one. The key is public and shared between all your apps: fine for testing on your own phone, not for publishing (anyone could sign an update to your sideloaded app). Gradle ignored `~/.android/debug.keystore` on the runner (measured: three different fingerprints in three runs), so the key is injected through the `android.injected.signing.*` Gradle properties. 

### 7b. Release signing (private key)
The caller passes `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD` to the gateway. A non-PR release build needs them plus `tool/signer_sha256.txt`, and fails before upload on a mismatch. A PR without secrets builds with the runner's throw-away debug key, for CI only.

**The owner's permanent key** has certificate SHA-256 `810e157600d8b4f8f9465f05398e9283fc0fd83dcc2a758cdd7cfedf328881b5`. It lives in the Actions secrets of `manager-assistant-ready` and in the owner's offline backup. The app template pins it, so generated apps inherit the pin. GitHub does **not** copy secrets into a generated repository: provision each new app once.

| Situation | Tool |
|---|---|
| **Every new app (normal path)**: use a fine-grained token with Contents: read/write, Workflows: write, Actions: read/write, Checks: read, and Secrets: write on both source and target repositories | `GH_TOKEN=... python3 tools/copy_signing_secrets.py OWNER/manager-assistant-ready OWNER/APP` |
| The source repository is gone: restore from the `.p12` backup | `GH_TOKEN=... KS_PASS=... python3 tools/set_signing_secrets.py OWNER/APP backup.p12` |
| A deliberately **separate** key (for example an app handed to a client) | `tools/create_release_keystore.py OWNER/APP --keystore ~/new.p12`, run from the app root; it needs `--replace-pin` when a pin exists |

**What makes an update install over the old version** (all of them, always):
1. Same certificate: enforced by the pin.
2. Same applicationId: do not change the pubspec `name` or `--org` after the first install.
3. A higher versionCode: the gateway sets it to pubspec `+N` plus the caller's run number, plus **2000**. The 2000 is a floor: earlier gateway versions built split APKs whose versionCode already carried Flutter's ABI offset (`arm64-v8a` = 2000 + number), and a FAT APK without it would look older than such an installed build. Do not rename `build-apk.yml` (its run number restarts at 1) and do not lower `+N`. The `APK ready` annotation shows the real versionCode.
4. The test channel is a different app (applicationId `.dev`), so it never updates, replaces or reads the client app's data.

An app first installed with a debug key must be uninstalled once; its local data is lost. Never commit a keystore or a password. Anyone holding the `.p12` and its password can sign an update to every app that uses it.

## 8. Caching
- **Flutter SDK + pub cache:** `subosito/flutter-action@v2` with `cache: true` and `pub-cache: true`. The SDK cache key follows channel/version/architecture; the pub cache key additionally appends the hash of `pubspec.lock`. With an unpinned version the SDK cache changes whenever a new release appears.
- **Gradle:** `gradle/actions/setup-gradle@v6` caches `~/.gradle`. Its own default is read-only on branches other than the default branch; this workflow sets `cache-read-only: false` so feature-branch/PR builds also save a cache. Set `gradle_cache_read_only: true` to stop that.
- GitHub scoping: a branch can read caches from itself and the default branch, not from sibling branches. The limit is 10 GB **per repository** (each app repository has its own, they do not compete), and unused entries expire after 7 days, so the first build of a new repository, or after a quiet week, is cold (about 6 minutes instead of 2-3).
- Check the "Post ..." steps and the Gradle job summary of a run to see hits/misses.

## 9. Branches, commits, Pull Requests
Agents work on a dedicated branch (e.g. `agent/<short-task>`), one concern per commit, never on the default branch. Push the branch, open a PR; the caller's `pull_request` trigger builds it through this workflow. The default branch only receives what the owner has tested on a device. Details: `engineer-in-charge/SKILL.md` section 4 and `flutter-ci-engineering/SKILL.md` section 3/8.

### 9a. Method check
`method-check.yml` (called by the ready caller on pull requests, as a separate job so it never blocks the APK build) runs `engineer-in-charge/scripts/agent_audit.py` on the target repository and fails on: missing `.agent/` files, a secret-looking string in `.agent/`, a vague status ("Done", "works"...) on any `implementation.md` inventory row, or `IMPLEMENTATION_STATE.md` / `HANDOFF.md` / `CHANGELOG.md` not changed in the PR. Warnings are reported but not fatal (`fail_on_warning: true` makes them fatal). The audit script is fetched from this repository at `gateway_ref` (default `main`); pin it to the same ref as the caller's `uses:`. The free-text "Verification log" at the end of `implementation.md` is deliberately not subject to the status check. Pushes to `main` are not checked: a repository created from the template has no `.agent/` state until the agent runs `init_agent.py`.

### 9b. Optional Ops gate and ledger (several agents on one project)
`ops-gate.yml` and `ops-ledger.yml` are reusable workflows for a repository where the owner deliberately uses several agents on one app (the `agent-orchestration` skill). Ops is opt-in; an ordinary single-agent PR needs no `.ops/` state and does not run this gate. Run `python3 .skills/agent-orchestration/scripts/init_ops.py --repo . --project "Name"` in the app only when coordination is needed. The initializer creates the `.ops/` state and copies `.agent/templates/ops.yml` as the caller if absent, never overwriting existing files. This gateway repository itself remains instructions-only.

The generated caller filters for exactly one standalone `Ops-Task: T-xx` declaration in the PR body. Only a valid declaration causes the PR gate to run; after merge, the ledger runs only for that marked PR. A manual `workflow_dispatch` can still regenerate the ledger. No card is needed for routine single-agent work.

**The gate** (called only for a PR with one valid standalone `Ops-Task: T-xx` declaration) enforces the task contract and fails that pull request when any of these is broken:
- no task id: the body needs `Ops-Task: T-xx`, or the branch must be `agent/<seat>/<T-xx>`;
- a file outside the **lane** of the card (the only files that task may write) - this is what keeps two agents from writing incompatible features;
- a **frozen path** was touched (`.ops/frozen.txt`: the spine and the contracts);
- the card itself was not updated in the same pull request (state, seat, resume_hint, ci);
- the state word is not one of `todo`, `ready`, `in_progress`, `blocked`, `done`, `abandoned`, or the card says `done` without a green CI.

**The ledger** is the execution order, computed from the front-matter of the cards: READY / IN PROGRESS / WAITING / BLOCKED / DONE. The **default branch is protected**, so CI cannot push it there (GitHub answers `GH006`); the ledger is therefore published on its own branch, `ops-ledger`, and shown in the run summary. One saved link for the owner:
```
https://raw.githubusercontent.com/<owner>/<app>/ops-ledger/.ops/LEDGER.md
```
The cards stay the only source of truth; the ledger branch holds a generated copy (one commit per run, never force-pushed). The scripts are `agent-orchestration/scripts/ops_ledger.py`, `ops_gate.py`, `seat_route.py`, `ops_task_filter.py` and `init_ops.py`; `fixtures/ops/run_tests.sh` is their self-test (46 checks locally; the gateway's `ops-selftest.yml` runs it on pull requests touching the layer).

## 10. Permissions and secrets
See `.agent/ACCESS.md`. In short:
- Agent token (fine-grained PAT, or whatever the agent platform stores as `AGENT_CLOUD_SONNET`): Contents RW, Pull requests RW, Actions RW, Metadata R on the target repos. An Actions secret is only visible to workflow runs, not to an external agent.
- Caller workflow: `permissions: contents: read` is enough.
- The caller passes the four `ANDROID_KEYSTORE_*` secrets explicitly. Secrets must be provisioned in each app repository; a template does not copy them.
- Never print or commit tokens.

## 11. Troubleshooting
Every failed run publishes a step summary with the tail of each log and an artifact `ci-logs` (pub-get, flutter-create, pre-build, analyze, test, build logs).

Download from a phone: open the run page in the browser and tap the artifact. From an agent:
```bash
curl -s -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/OWNER/REPO/actions/runs/RUN_ID/artifacts"
curl -sL -o logs.zip -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/OWNER/REPO/actions/artifacts/ARTIFACT_ID/zip"
```
`engineer-in-charge/scripts/gh_ci.sh` (the single copy; the duplicate in `flutter-ci-engineering` was removed): `wait` waits for the run of your HEAD commit (`EXPECT_SHA` overrides it), so a stale green run is never reported; `result <branch>` prints the failure tail or the `APK ready` annotation and the artifacts. Its `log`, `notes` and `download` commands read release assets that this workflow does not create, so they only apply to release-based legacy pipelines.

| Symptom | Likely cause / action |
|---|---|
| "Invalid workflow file ... workflow is not reusable" / `uses` not found | Path or ref wrong, or repo private without Actions access. Check `owner/repo/.github/workflows/flutter-android-build.yml@ref` |
| "No pubspec.yaml in ..." | Set `working_directory` |
| `android/ is missing and android_scaffold=never` | Use `auto`, or commit `android/` |
| `flutter pub get` fails: SDK constraint | App needs a different Dart/Flutter: set `flutter_version` |
| Analyze fails | Warnings/errors are fatal by design; fix them. Infos are not fatal |
| Gradle/Java errors (e.g. "requires Java 21") | Set `java_version` to what the Android Gradle Plugin needs |
| Plugin/dependency behaviour changed between builds | Unpinned Flutter or dependencies: pin `flutter_version`, commit `pubspec.lock`; compare toolchain in the run's "Toolchain" summary (see skill lesson L1) |
| "No files were found" on APK upload | Build did not produce an APK; read `build.log`; check `working_directory` |
| Builds are slow every time | Check cache hit/miss; `pubspec.lock` missing; first run on a new branch |
| PR opened by an agent did not start CI | PR was created with `GITHUB_TOKEN`; create it with the agent's PAT |

## 12. Extending the gateway
- **New skill:** add `.skills/<name>/SKILL.md` (frontmatter `name`, `description`), keep its files together, and update **all** the places that enumerate the skills: section 1, the directory tree in section 3, the table in section 4, the table in `.agent/README.md`, and the count in the closing paragraph below. A skill the README does not mention does not exist for the next agent.
- **New workflow** (e.g. app bundle, signing): add `.github/workflows/<name>.yml` with `on: workflow_call`, declare inputs/permissions explicitly, lint it, add a smoke job, and list it in the directory tree in section 3 and in the caller that uses it.
- **Change the Android build:** edit the one workflow on a branch, then follow the upgrade process in section 7 (new tag, one app first). Run the smoke test (Actions -> "Smoke test" -> Run workflow) before relying on it.
- Lessons that apply to all projects belong in the relevant skill (as the skills themselves ask); project facts belong in the target repo's `.agent/`.

## Continuing this work from another conversation
Start with `docs/STATUS.md` (state, how the owner works, how to start, verified vs not), then `docs/JOURNEY.md` and `docs/BACKLOG.md`. In a fresh sandbox run `.skills/engineer-in-charge/scripts/setup_sandbox.sh`; pure-Dart tests of an app run with `.skills/engineer-in-charge/scripts/pure_dart_tests.py`; sandbox facts are in `.skills/engineer-in-charge/references/harness-tools.md` section 8.

## Verification status of this repository
Verified for v1.1.0 (2026-11-19): the `Resolved dependencies` report on a real `flutter pub deps --json` (all four smoke builds; the fixture has no plugins, so the platform-implementations part shows `none` there); `gh_ci.sh wait` hints verified live on a throw-away repository (PR merged then a new commit; branch without a PR); `pure_dart_tests.py` from an empty cache (downloads a plain Dart SDK, runs 61 tests in 8 s); `setup_sandbox.sh`; the smoke test with signing assertions stays green.

Verified on GitHub Actions:
- Reusable workflow built the smoke app (debug) and a template-generated app (release, 42 MB), including generating `android/`, analyze, test, APK upload, failure diagnostics (annotation + `ci-logs` artifact).
- **Cross-repository call:** a repository generated from the template (name with hyphens) called this workflow from another repository, built green, and reported `package=com.moamen.<pubspec name>`.
- **Stable signing:** three consecutive runs produced the same certificate fingerprint (and, for the same commit, a bit-identical APK).
- Cache effect on the same ref: cold 5 min 48 s, warm 2 min 16 s.
- `actionlint` 1.7.12 with shellcheck; gateway scripts run on a scratch repository; `gh_ci.sh wait`/`result` work against a template-generated repository.

- **HTTP-only path:** every step of `.agent/HTTP_ONLY.md` sections 8, 1a, 2, 1, 3, 4, 5, 6 and 7 was executed with REST calls only (no git): repository generated from the template, single-file commit, multi-file Git Data commit, pull request, build matched by `head_sha`, annotations and artifact listing. The build that went green was exactly the commit written through the API, with `package=com.moamen.http_test`.

- **Automated in `smoke-test.yml` (every PR touching workflows):** actionlint; pinned debug build; release build; `pre_build_command` (asserts it runs after the scaffold, in `working_directory`); `fixed_debug_keystore: false`; and assertions that debug and release are signed with the fixed key and that disabling it changes the signer. `canary.yml` builds the latest stable Flutter weekly (a red canary means Flutter drifted, not that the pipeline broke).
- **Verified manually, not automated:** `android_scaffold: never` without `android/` fails with `android/ is missing and android_scaffold=never`; an invalid pubspec name (`My-App`) fails early with a clear error. They cannot be automated inside the smoke test because a job that calls a reusable workflow cannot use `continue-on-error`.
- Not verified: installing the APK on a device (the owner does that), release signing with a private key, and apps with native plugins that need Android changes (use `pre_build_command`). Also not verified: downloading the artifact zip through the redirect (my sandbox cannot reach the blob host) and the unchanged bash/git path for the four skills' scripts beyond `init_agent.py`, `orient.sh`, `agent_audit.py`, `gh_ci.sh wait` and the four ops scripts.

Lessons from the real runs that are built into the workflow: `flutter create` generates an `analysis_options.yaml` referencing `flutter_lints` (analysis failed) and takes the project name from the directory; Gradle ignored the default debug keystore location; the Flutter SDK cache is about 1.6 GB and the Gradle cache about 1.3 GB per repository. GitHub announced that `ubuntu-latest` moves to Ubuntu 26 from 19 Oct 2026; Java is installed by the workflow, so this should be harmless.
