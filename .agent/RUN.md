# Delivery recipe: from an app idea to a green build with an APK

Use this when the owner gives an app idea or a change request. It is the sequence the owner expects; the rules behind it are in the Engineering in Charge skill. Variables: `OWNER=moamenessamseja-web`, `APP=<repo name>`, `GW="${TMPDIR:-/tmp}/gateway"` (see `README.md`), `GH_TOKEN` in the environment (never in files, URLs or logs; see `ACCESS.md`).

No bash/git in your harness? Do the clone/commit/push/PR/build/report parts through the GitHub REST API as described in `HTTP_ONLY.md`; the order and the report format here still apply.

Auth for git, without storing the token: `AUTH="Authorization: Basic $(printf 'x-access-token:%s' "$GH_TOKEN" | base64 -w0)"` then `git -c http.extraheader="$AUTH" <push|fetch|clone ...>`.

## A. New app (a new repository from the template)
1. Read `.agent/README.md`, `engineer-in-charge/SKILL.md` and `flutter-ci-engineering/SKILL.md`; then activate only other skills that match the brief. Copy the owner's complete idea and brief verbatim into the new app's `.agent/BRIEF.md` (do not summarize, translate, or silently narrow it).
2. Agree with the owner on `APP` (repository slug; lowercase, hyphens are fine), the Dart package name (`snake_case`), organization, and launcher label. The package name becomes the applicationId `<org>.<name>` (default org `com.moamen`) and cannot change after the first install on the phone. Do not guess identity or build/install before the owner approves it.
3. Create the repository (public) from the template:
   `curl -s -X POST -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/repos/$OWNER/Flutter-App-Template/generate -d '{"owner":"'$OWNER'","name":"'$APP'","private":false}'`
   Wait a few seconds, then clone it with the `AUTH` header.
4. Work inside it (section C). First command in a new app: `bash tool/rename_app.sh <package_name> "<Launcher label>" [--org com.example]` (it sets the pubspec name, imports, launcher label and optionally the org). Existing app instead: clone it, skip to C.

## B. Existing app
Clone it, read its own `.agent/` after the gateway, inspect before changing anything.

## C. Implement, push, build
1. Run `bash $GW/.skills/engineer-in-charge/scripts/orient.sh .`; read this app's `.agent/` memory before editing. If there is no `.agent/`, run `python3 $GW/.skills/engineer-in-charge/scripts/init_agent.py --project "<approved app name>" --stack "Flutter/Android" --repo .`, and place the owner's exact request in `.agent/BRIEF.md`. The central gateway stores instructions only, never app state. If `.agent/HTTP_ONLY.md` exists, add it to the index in `.agent/README.md`.
2. **Normal mode is one agent, app `.agent/` memory, feature branch, PR and CI. No `.ops/` setup, Ops task card, or Ops caller is required.** Only when the owner explicitly wants parallel task ownership or conflict reduction, initialize Ops with `python3 $GW/.skills/agent-orchestration/scripts/init_ops.py --repo . --project "<approved app name>"`. It never replaces existing files; review any pre-existing Ops caller separately because initialization leaves it untouched.
3. Branch `agent/<short-task>`; small commits; never commit to `main`.
4. Commit `pubspec.lock` if it exists (the pub cache key uses its hash). If it does not exist yet: dispatch the repo's `lockfile.yml` dispatcher on the feature branch (the reusable workflow commits `pubspec.lock` as `github-actions[bot]`; it refuses `main`), or pin exact versions from the `Resolved dependencies` annotation of a green build. Keep `pubspec.yaml` dependencies pinned exactly. Design work: `design` skill. Proven plugin versions and patterns: the template's `docs/RECIPES.md`.
   Before pushing, run the pure-Dart tests: `python3 $GW/.skills/engineer-in-charge/scripts/pure_dart_tests.py .` (seconds; widgets/plugins are verified only by CI). **Push early**: the sandbox can be reset and unpushed work is lost.
5. Push the branch. If the repo has the `lockfile.yml` dispatcher and no committed `pubspec.lock`: dispatch it on the branch, wait for the bot commit, then **re-read HEAD** (the lock commit) before opening the PR. Open the Pull Request (`POST /repos/$OWNER/$APP/pulls`) with that HEAD; the PR starts the `Build APK` workflow. When waiting, set `EXPECT_SHA` to the PR head (the lock commit), not the pre-lock SHA.
6. Wait: `REPO=$OWNER/$APP bash $GW/.skills/engineer-in-charge/scripts/gh_ci.sh wait <branch> 270` (exit 0 green, 1 red, 2 still running: call again). It waits for the run of your HEAD commit (override with `EXPECT_SHA`); `result <branch>` then prints the annotations (failure tail or `APK ready` with `tests=`/`analyze=`) and the artifact. `status <branch>` shows the last runs.
   `wait` may print a harmless Python traceback while the run has not been created yet; just let it continue. Only `push-run`, `status` and `wait` of that script apply here; its `log`/`notes`/`download` expect release assets that this pipeline does not produce.
7. Red build: read the failure annotation (the tail of the failing log), fix on the same branch, push, wait again. After three failures with the same cause, stop and report (loop rule in the skill).
   ```bash
   RUN=<run id>; J=$(curl -s -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/repos/$OWNER/$APP/actions/runs/$RUN/jobs | python3 -c "import sys,json;print(json.load(sys.stdin)['jobs'][0]['id'])")
   curl -s -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/repos/$OWNER/$APP/check-runs/$J/annotations | python3 -c "import sys,json;[print(a['title'],'\n',a['message']) for a in json.load(sys.stdin) if a['annotation_level']=='failure']"
   ```
8. Green build: read the `APK ready` annotation the same way (`a['title']=='APK ready'`) and the artifact id: `GET /repos/$OWNER/$APP/actions/runs/$RUN/artifacts`.

## D. Report to the owner (exactly these items, short, in Arabic)
- Repository and PR links; branch name.
- **Commit SHA** that was built (the owner quotes it back when confirming the install).
- Build result and run link; the APK download place: run page -> Artifacts -> `android-apk` (link `https://github.com/$OWNER/$APP/actions/runs/$RUN`).
- The package name (applicationId), the single FAT APK's filename/size (`<app>-build-<N>.apk`), its native libraries (`arm64-v8a,armeabi-v7a`), versionCode, minimum Android API, channel (`client` from `main`, `test` elsewhere), and signing fingerprint. The gateway rejects a non-PR release unless the private key and `tool/signer_sha256.txt` match.
- What was verified and what was not, using the verification ladder (typically: "CI green, APK built; not run on a device").
- Open questions or decisions that need the owner.

## E. After the owner's feedback
Continue on the same branch (or a new `agent/<task>` branch) and repeat C and D. Merge to `main` only when the owner says the build was tested on the phone.

## Accidents and surprises
- Before assuming who did something (a merge, a closed PR), read `merged_by` and the issue events through the API. A family member once merged a PR by tapping the phone.
- `gh_ci.sh wait` prints a hint when no run of your commit appears (typically: the PR was closed or merged, so new commits build nothing; open a new PR).
- The sandbox may reset (tools and clones disappear): `bash $GW/.skills/engineer-in-charge/scripts/setup_sandbox.sh <owner/repo> ...`. Facts about the sandbox: `harness-tools.md` section 8.

## Known limits
- A non-PR release requires the private Release keystore secrets and pinned `tool/signer_sha256.txt`. PR builds without secrets use a runner-generated Debug key and are not Release updates. For every new app, provision the owner's permanent key once: `python3 $GW/tools/copy_signing_secrets.py OWNER/manager-assistant-ready OWNER/APP` (needs only `GH_TOKEN`; see README section 7b).
- `android/` is generated on each build, so native customisation (permissions, icon, label) needs a pre-build step; see `flutter-ci-engineering/references/android-ci-injection.md` and the `pre_build_command` input.
- Every new repository starts with a cold cache: the first build takes about 6 minutes, later ones about 2-3.
