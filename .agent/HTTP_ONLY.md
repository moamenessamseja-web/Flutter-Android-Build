# HTTP-only agent profile (no bash / no git)

Use when the harness has only HTTPS + JSON (no shell, git or filesystem). Everything the git+bash path does works against the GitHub REST API. Owner: `moamenessamseja-web`; replace `<REPO>`/`<PATH>`. If bash+git exist, prefer the normal path (`ACCESS.md`). Requires an HTTP tool with headers/method/JSON body + base64; GET-only tools can read and monitor, not write.

## Auth
- Token from the owner/secret store (`GH_TOKEN`). Every request: `Authorization: Bearer $GH_TOKEN`, `Accept: application/vnd.github+json`.
- Never put the token in a URL, file, commit, PR body or log; never print it.
- Base: `https://api.github.com/repos/moamenessamseja-web/<REPO>`. Gateway docs are public: `https://raw.githubusercontent.com/moamenessamseja-web/Flutter-Android-Build/main/<path>` — read `.agent/README.md` first.

## Read / branch / write
- Read: `GET /contents/<PATH>?ref=<branch>` → base64 `content`; keep `sha` (required to update).
- Branch (never main): `GET /git/ref/heads/main` → sha; `POST /git/refs` `{"ref":"refs/heads/agent/<task>","sha":"<base>"}`.
- One file: `PUT /contents/<PATH>` `{"message","content"(base64),"branch","sha"(if updating)}`. One concern per commit; say why + what was not run locally.
- Many files, one commit (Git Data): `POST /git/blobs` (utf-8) per file → `POST /git/trees` `{"base_tree","tree":[{path,mode:"100644",type:"blob",sha}]}` → `POST /git/commits` `{"message","tree","parents":[head]}` → `PATCH /git/refs/heads/agent/<task>` `{"sha"}`. Update `.agent/` memory in the same push when it exists.

## PR + CI
- `POST /pulls` `{"title","head":"agent/<task>","base":"main","body"}` — use the agent PAT: a PR opened with `GITHUB_TOKEN` does not start CI (API-created PRs only; a human PR from the web UI always triggers).
- No PR trigger? `POST /actions/workflows/build-apk.yml/dispatches` `{"ref":"agent/<task>"}`.
- Poll `GET /actions/runs?branch=agent/<task>&per_page=1` (~20s). Before trusting `success`, match `head_sha` to the commit you wrote — a stale run can be green for old code.
- Result: `GET /actions/runs/<id>/jobs` → `GET /check-runs/<job>/annotations` (failure entries; on success "APK ready" gives applicationId, size, SHA-256, signer).
- Artifact: `GET /actions/runs/<id>/artifacts` → `archive_download_url` with the Bearer header. Measured: answers 302 to a pre-signed `*.blob.core.windows.net` URL. Not verified: whether forwarding Authorization to that URL breaks the download; disable forwarding if it fails.

## New app
`POST /repos/moamenessamseja-web/Flutter-App-Template/generate` `{"owner":"moamenessamseja-web","name":"<app>","private":false}` → wait, then branch/write as above. Run `tool/rename_app.sh` first (any bash seat): it sets the identity AND resets `.ops/`. The applicationId `com.moamen.<name>` is fixed after the first install.

## Rules that do not change
- Never push main; branch + PR. Red build: read annotations, fix on the same branch; three failures with one cause → stop and report.
- Report in Arabic: repo+PR, branch, built SHA, run link, artifact place (run page → Artifacts → android-apk), applicationId, size, signer, verified vs not, open decisions.
- Ladder: read → sanity → CI green → artifact inspected → owner device. Never claim a level you did not reach; an HTTP commit is not a green build.
- Stop gate (no bash): via `GET /commits/<sha>` confirm this session updated `.agent/` memory (when present), the branch head is your last commit, and STATE carries today's date.
- `gh_ci.sh push-run/status/wait` are pure curl — translate 1:1; its log/notes/download read release assets this pipeline does not produce (use annotations + artifacts above).
