# BACKLOG — ما تبقى، مع سجل الموجات، 2026-12-16

Legend: [open] لم يبدأ · [partial] أُنجز بعضه · [manual] تحقق يدويًا لا آليًا · [implemented, not yet verified] نُفّذ ولم يتحقق بعد · [done] اكتمل بدليل التحقق المحدد.

## موجة 2026-12-15 — جعل Ops اختيارية وتوحيد مسار اللغة

حالة التغييرات التالية: **implemented but unverified**. لا توجد نتيجة Build APK أو PR CI خضراء لهذه الفروع، ولا `Pull Request`، ولا دمج. نجح Lockfile workflow للقالب، لكنه لا يتحقق من بناء التطبيق. وجود tag `v1.3.1` على `main` سابق لهذه الموجة؛ التغييرات أدناه غير منشورة في tag.

1. [implemented, not yet verified] **بوابة Flutter هي المسار الافتراضي:** فكرة المالك وbrief كما هما، اختيار هوية التطبيق معه، قراءة البوابة والمهارات المناسبة، إعداد `.agent/` في مستودع التطبيق، ثم `feature branch` و`Pull Request` و`CI`. لا تتطلب هذه الخطوات `.ops/` أو بطاقة أو `ledger`.
2. [implemented, not yet verified] **Ops اختيارية:** `init_ops.py` يضيف ملفات الطبقة وcaller عند اختياره ويحافظ على الملفات الموجودة. فحص العقد لا يطبق إلا على تصريح واحد صحيح `Ops-Task: T-xx`. تحديث `ledger` يكون بعد دمج بطاقة معلّمة أو يدويًا عند الحاجة.
3. [implemented, not yet verified] **سياسة لغة التطبيق:** اختيار اللغة داخل التطبيق يتبع `Locale` والاتجاه، ولا يغير لغة الجهاز أو تطبيقًا آخر. تشير أمثلة Facebook وMANUS إلى إعداداتهما الرسمية. يعتمد خيار Android لكل تطبيق على دعم التطبيق والنظام.
4. [implemented, not yet verified] **بوابة HTTP-only:** نسخة `.agent/HTTP_ONLY.md` في البوابة نُسخت حرفيًا من ملف القالب لتلبية drift check.

**نقاط التنفيذ والاختبارات المحلية حتى 2026-12-16:**
- بوابة `Flutter-Android-Build`: الفرع `agent/ops-optional-language`، code checkpoint `5c155df1893b0d6a139dee67922886793a1503be`. شُغّل `bash fixtures/ops/run_tests.sh` محليًا بعد آخر تعديل: **46/46** ناجحة.
- قالب `Flutter-App-Template`: الفرع `agent/ops-optional-language`، lockfile checkpoint `35b61346fd2add704051fac7d8f25a9848ae65de`. شُغّل `bash tool/ci_android_selftest.sh` محليًا: **42/42**؛ Lockfile workflow نجح، لكن Build APK CI لا يزال غير متحقق.
- Lockfile run [49460724219](https://github.com/moamenessamseja-web/Flutter-App-Template/actions/runs/49460724219) نجح على source SHA `c3b311bb65de6876f70b9812f77fe6593dba0502` وأنشأ commit البوت أعلاه. Build APK RED run [49457327989](https://github.com/moamenessamseja-web/Flutter-App-Template/actions/runs/49457327989) كان اختبارًا سلبيًا متوقعًا على SHA القديم `9256b90c7638d7bcb796a841f0a05eb56214002b`، وليس نتيجة للكود الجديد.
- نتائج الاختبارات المحلية وLockfile لا تثبت نجاح Build APK أو `PR CI`. يبقى كل PR بلا دمج حتى يراجع المالك؛ ولا تُحوّل حالة الموجة إلى `[done]` قبل دليل CI والمراجعة.

## Multi-seat orchestration layer (v1.2.0 → v1.3.1 waves)
1. [done] **Ops layer in the gateway:** `.skills/agent-orchestration/` (protocol, seat registry, templates, 4 scripts), reusable `ops-gate.yml` + `ops-ledger.yml`, `ops-selftest.yml`, `docs/ORCHESTRATION.md`, `fixtures/ops/` self-test (33 checks). Evidence: self-test green, `Ops self-test` green on the PR, gate green from a second repository, and a probe PR rejected for touching a file outside its lane.
2. [done — historical default, superseded on the current feature branch] **The earlier template shipped the layer with every new app:** `.ops/` and `ops.yml` were merged in Flutter-App-Template #11. The 2026-12-15 feature branch changes the default to opt-in; it is not merged or released yet.
3. [done] **Tag and repoint:** `v1.2.0` published (Release on the gateway); the template caller repoints from the gateway branch to the tag - merged (template #13), and `main` now equals the tag tree.
4. [done] **Protected-branch defect (found by the merge):** the ledger job could not commit to `main` (`GH006`). Fixed: the ledger is published on the `ops-ledger` branch, one commit per run, never force-pushed; the default branch stays protected. Live proof: the `Ops` job on the template's `main` is green and the queue is published (tip `daa79404`).
5. [open] **Optional Ops end-to-end experiment:** if the owner opts in, run one card on a real app (architect card → worker seat → gate → owner merge → ledger regenerates) and record the run ids. This is separate from the `AppLanguage.code` defect and is not a prerequisite for its fix; fixture T-02 remains only to exercise ledger behavior.
6. [open] **Measure the unmeasured seats:** most of the anonymous ids (seatB … seatL) have no probe row yet. Probe = create a branch, commit one file, open a PR, green build; the owner records the result privately. Until then the router warns before handing that seat a writing task.

## Gateway
1. [done] **Reproducible dependencies without Flutter (D1a+D1b):** `Resolved dependencies` now lists ALL transitive packages sorted `name@version` (GW#19, smoke 46120996898; live 27-package `all:` annotation in zz-v111-probe run 46150530571). Reusable `lockfile.yml` (`workflow_call`, `contents: write`, refuses main) commits `pubspec.lock` as github-actions[bot] (GW#20, smoke 46121079495 + drift 46121079540). Executable acceptance on zz-lock-probe: dispatch 46150685505 → bot commit `4b184e0`, main-refusal guard 46150687874, build at bot HEAD 46150925896 android GREEN, lock publicly readable without auth. Template dispatcher PR #8 awaits owner merge.
2. [open] **Release signing with a private key:** design = secrets passed by name from the caller (`ANDROID_KEYSTORE_BASE64` ...), `fixed_debug_keystore: false`, a release workflow input. Needs the owner's decision on where the key lives and who may publish.
3. [manual] `android_scaffold: never` without `android/` and an invalid pubspec name fail with clear errors; they cannot be tested inside the smoke test (a job that calls a reusable workflow cannot use `continue-on-error`). Option: a dedicated negative-test workflow that dispatches a run and asserts its failure through the API.
4. [open] **Artifact and log download from environments that can reach the blob hosts** (`*.blob.core.windows.net`): not exercised; whether forwarding the `Authorization` header to the redirect breaks the download is unknown (see `.agent/HTTP_ONLY.md`). Measured 2026-11-27 in a sandbox with a domain allowlist: the artifact zip and job-log URLs redirect to a blocked host, so results there come only from check-run annotations.
5. [partial] **Other harnesses (D7):** Qwen row filled (measured: multi-PR orchestration + probe + correct sequencing, INTERRUPTED by credit exhaustion, harness mode unconfirmed, standard probe NOT run → partial). GLM resume-agent row added (HTTP-only REST mode, measured). DSH BOX, MiniMax, Kimi still empty on purpose: fill only after listing each harness's real tools. Never mark a row verified without the standard probe. 2026-12-03: **Dola** row measured (REST-only standard probe; throwaway PR #10 in Flutter-App-Template, build 47062439861 green; no device test). Recorded limitation: fine-grained PAT restricted to selected repos returns 403 on writes to newly generated repos until added to the token.
6. [open] **Flutter pin maintenance:** `3.47.9` is pinned in callers and the smoke test; the weekly `canary.yml` shows drift against the latest stable. Update through the upgrade process.
7. [open] Make `method-check` friendlier for docs-only or tiny PRs if it becomes noisy (it requires `IMPLEMENTATION_STATE.md`, `HANDOFF.md`, `CHANGELOG.md` to change in every PR).
8. [open] A guard for "PR closed but the branch keeps receiving commits": `gh_ci.sh wait` now prints a hint; a GitHub check or comment is not built.
9. [done] **Placeholder + secret audit hardening (C3+C4, GW#16):** any `<<…>>` (any case), list items ending `…`, table cells exactly `…` → WARN; secret regex widened (`gho_/ghu_/ghs_/ghr_`, PRIVATE KEY blocks, `xoxb-`, `ya29.`). Committed clean/vague/secret/placeholder fixtures + a seconds-long smoke job (run 46120691269, all 7 jobs green).
10. [done] **Method-check bootstrap (C1, GW#14):** when `.agent/IMPLEMENTATION_STATE.md` is absent the audit takes the bootstrap path (notice, full audit skipped) instead of failing. Three-case acceptance on zz-c1-probe: fresh→GREEN (46120507349), vague→RED (46120630886), memory-deletion→RED (46120667247). Live: TPL#7 + zz-v111-probe method GREEN with bootstrap notice at v1.1.1.

## v1.1.1 wave — closed with evidence (2026-11-28/29)
C1 bootstrap (GW#14) · C2 drift-check (GW#15) · C3+C4 audit hardening + D4 fixtures/self-test (GW#16) · C5 lock guidance (GW#17) · C6 script robustness (GW#18, scratch 17/17) · D1a full deps (GW#19) · D1b lockfile workflow (GW#20) · D5 dependabot (GW#21) · C7 tag `v1.1.1` = main `afbe856` + Release + one-app-first probe (zz-v111-probe run 46150530571 GREEN). B1 flutter_lints (TPL#6) merged `445f96b`. Rollout finalized: TPL#7 `e8107c4` + TPL#8 `8c8f4af` merged; ready-file PR #23 merged `54450d4` (drift GREEN 46230008742); D1b template-dispatcher acceptance 46230070669 → bot `e51564b`, guard 46230072961; both repos only `main`. Full ledger with run ids: `STATUS.md` → Completion ledger.

## Owner decisions / taps still open
- **D3 branch protection [OWNER taps]:** gateway `main` require PR + smoke checks (incl. signing assertions); template `main` require `android` (+ `method` now bootstrap-fixed). Brief prepared in the session report.
- **D2 release signing [OWNER DECISION FIRST]:** Termux `keytool`, offline backup discipline, key-loss = permanent Play identity loss, secret names, `build_target: apk|aab`, `fixed_debug_keystore: false`, target `v1.3.1`. Wait for explicit choices.
- **D6 per-ABI artifacts [OWNER]:** ~42MB fat zip vs ~18MB arm64-only; more artifacts/complexity. Implement only if chosen.
- **Archive probe [OWNER]:** `zz-v111-probe` still live (zz-c1-probe + zz-lock-probe already archived). Never delete; evidence snapshotted in STATUS.md.

## Template (`Flutter-App-Template`)
1. [manual] v2 is merged (PR #4, 2026-11-27) and was tested end to end: a repository created from it was renamed, built green in CI and the APK ran on the owner's phone (label and first screen). Not exercised on a device: the notifications and `SharedPreferences` APIs (recipes only, no code uses them). The throw-away repository `zz-tpl-e2e` must be archived, never deleted: its run 45966298363 is cited evidence in `docs/RECIPES.md`; key facts are snapshotted in `STATUS.md` (2026-11-28).
2. [open] A real `PrefsStorage` and a `notifications` skeleton are recipes, not code: add them as code only when a second app needs them.
3. [open] Design skill review (the owner reports the card/widget sizes in addadi differ from the design foundation; the design skills are being reviewed in other conversations).

## Reference app (`addadi`)
Paused. Open items are in its `.agent/IMPLEMENTATION_STATE.md` (photos, PDF export, font, signing, LICENSE, exact pins).


## Template hardening wave (2026-12-08 → 2026-12-09)
1. [done] **Merge order:** Flutter-App-Template #14 merged first, then the gateway PR #30 (HTTP_ONLY drift is byte-checked against template main); the drift job was green after both.
2. [done] **Tag and pin:** `v1.3.0` tagged on the gateway (`b64ffb8`, Release published); template card T-04 (PR #17) bumped `ops.yml` ref + `gateway_ref` together. `v1.3.1` (docs wave) is picked up by card T-05.
3. [open] **Centralize the language check:** move the Arabic-ratio check from the template's inline `Script check` step into `ops-gate.yml` (or a shared script) for v1.3.1+.
4. [open] **Template `.agent/` memory:** run `init_agent.py` there so method-check leaves bootstrap mode.
5. [done] **Template lockfile dogfood:** Lockfile dispatcher run on the T-03 branch (pubspec.lock committed by the bot).
6. [open] **Seats v2 rollout:** generated apps inherit the anonymous registry; existing apps (addadi) keep v1 until a card updates them — the router still supports v1.
