# STATUS — حالة البوابة، 2026-12-16

## FAT APK وقناتا العميل/التجربة — 2026-12-17 (فرع `agent/fat-apk-channels`)

- قرار المالك: ملف واحد FAT فيه `arm64-v8a` و`armeabi-v7a` (بدون `x86_64`)، باسم `<app>-build-<N>.apk` بلا تاريخ، وقناتان: `client` من `main` و`test` (معرّف `.dev`) من أي فرع.
- رقم versionCode = رقم البناء + 2000 حتى لا يُرفض الـ FAT فوق نسخة منفصلة مثبتة (build 75 كان 2075).
- متحقق على CI: اختبار الدخان للقناتين وأسماء الملفات والمكتبات، وبناءا القالب (عميل 79 بـ versionCode 2079 وتجربة 78، حجم 29 ميجا، الحد الأدنى لأندرويد 24). غير متحقق: التثبيت على الهاتف.
- التطبيقات الأخرى (`be-tak` و`note--book-` و`control-room` و`cafe-manager` على `v1.1.1`، و`addadi` على `v1.0.0`) لا تتأثر حتى تحرّك التثبيت.

## توقيع Release الدائم — 2026-12-17 (فرع `agent/signing-provision`، البوابة PR #38 والقالب PR #24)

- المفتاح الدائم هو نفس مفتاح مساعد الإدارة (`810e1576…81b5`). يُنقل لكل تطبيق جديد مرة واحدة بالأداة `tools/copy_signing_secrets.py`.
- متحقق على CI: بناءان للقالب (72 و73) بنفس البصمة و`versionCode` متزايد. غير متحقق: تثبيت 73 فوق 72 على الهاتف.

## الحالة الحالية — 2026-12-16

الإصدار `v1.3.1` موجود على `main` من قبل هذه الموجة. تغييرات جعل Ops اختيارية وتحديث التوجيه اللغوي موجودة على فرعين ولم تُنشر في tag.

قيم SHA أدناه هي رؤوس التنفيذ التي اجتازت Actions وقت التوثيق. هذا الملف جزء من تحديث توثيقي وقد يتقدم رأس PR عنه؛ عند أي تقدم للرأس، المرجع النهائي هو Actions المرتبطة بأحدث `head_sha`.

| المستودع | الفرع ورأس التحقق | الاختبار المحلي | الحالة |
|---|---|---|---|
| `Flutter-Android-Build` | `agent/ops-optional-language` — `74a842f599d4904f41b4fabb85034219e55a411e` · [PR #35](https://github.com/moamenessamseja-web/Flutter-Android-Build/pull/35) | `bash fixtures/ops/run_tests.sh` — **46/46** ناجحة | 9/9 checks خضراء على رأس PR المسجل؛ المراجعة والدمج للمالك |
| `Flutter-App-Template` | `agent/ops-optional-language` — `886cbd9a0bae5a9b633775781b6a0f640c498fe4` · [PR #21](https://github.com/moamenessamseja-web/Flutter-App-Template/pull/21) | `bash tool/ci_android_selftest.sh` — **42/42** ناجحة | 3/3 checks خضراء، بينها analyze/tests/Build APK؛ المراجعة والدمج للمالك |

نجح PR القالب #21 على SHA `886cbd9a0bae5a9b633775781b6a0f640c498fe4`: [Build APK 49738633451](https://github.com/moamenessamseja-web/Flutter-App-Template/actions/runs/49738633451) أكمل التحليل والاختبارات وبناء APK ورفع الـartifact، و[Script check 49738632799](https://github.com/moamenessamseja-web/Flutter-App-Template/actions/runs/49738632799) نجح. نجح PR البوابة #35 على SHA `74a842f599d4904f41b4fabb85034219e55a411e`: [Drift check 49739254504](https://github.com/moamenessamseja-web/Flutter-Android-Build/actions/runs/49739254504)، [Ops self-test 49739254517](https://github.com/moamenessamseja-web/Flutter-Android-Build/actions/runs/49739254517)، و[Smoke test 49739254613](https://github.com/moamenessamseja-web/Flutter-Android-Build/actions/runs/49739254613) نجحت؛ الـSmoke شغّل analyze/tests وبناء debug/release APK.

كان فشل Drift الأول على SHA `104d147` لأن المقارنة استخدمت template `main` قبل الدمج؛ وبعد جعلها تقارن فرع الميزة المناظر، كشف تشغيل `ae13799` افتراضًا غير صحيح بوجود `.ops/seats.json` في قالب حذف ملفات Ops منه عمدًا. عولج الأمران في workflow، وأصبح Drift أخضر على SHA `74a842f`. لا يوجد دمج أو تحقق على جهاز المالك. تشغيل RED القديم [49457327989](https://github.com/moamenessamseja-web/Flutter-App-Template/actions/runs/49457327989) يبقى اختبارًا متوقعًا قبل الإصلاح، وLockfile [49460724219](https://github.com/moamenessamseja-web/Flutter-App-Template/actions/runs/49460724219) نجح على source SHA `c3b311bb65de6876f70b9812f77fe6593dba0502` وأنشأ lockfile. لا تسجل الموجة على أنها `done` قبل مراجعة المالك ودمجه.

المسار الافتراضي للتطبيق يبدأ بفكرة المالك وbrief كما هما، واختيار هوية التطبيق معه، ثم قراءة بوابة Flutter والمهارات المناسبة وإعداد `.agent/` في مستودع التطبيق. بعد ذلك يكون العمل على `feature branch` ثم `Pull Request` و`CI`. لا يلزم `.ops/` أو بطاقة أو `ledger`.

طبقة Ops دليل متقدم اختياري عند طلب التوازي أو وجود حاجة عملية. عند تشغيل `init_ops.py` يضيف الملفات المختارة ويحافظ على الموجود. لا يُفحص عقد المهمة إلا عند تصريح صحيح `Ops-Task: T-xx`. يُحدّث `ledger` بعد دمج بطاقة معلّمة أو يدويًا عند الحاجة.

اختيار لغة التطبيق يخص التطبيق نفسه ويتبع `Locale` واتجاه النص، ولا يغيّر لغة الجهاز أو تطبيق آخر. أمثلة Facebook وMANUS تخص إعدادات اللغة الرسمية لكل تطبيق. خيار Android للغة كل تطبيق يتوفر بحسب دعم التطبيق والنظام.

حالة التطبيق وذاكرته تُحفظ في مستودع التطبيق. هذا المستودع المركزي يقتصر على التعليمات؛ لا تنشئ هنا `.agent/IMPLEMENTATION_STATE.md` أو ذاكرة تطبيق.

**Read this first if you are a new conversation (any Claude model) asked to continue or maintain this gateway.**
The full story is in `JOURNEY.md`, what is left in `BACKLOG.md`. Rules for agents working on *other* repositories are in `.agent/README.md`.

## What exists (three repositories, all public, owner `moamenessamseja-web`)
| Repository | Role | Version / state |
|---|---|---|
| `Flutter-Android-Build` (this one) | the gateway: reusable build workflow, PR method check, ops gate + ledger workflows, four skills, agent entry point, scripts | **current tag `v1.3.1`** (the ops layer, anonymous seats; Release published). The build callers still pin `v1.1.1` — the ops caller pins `v1.3.1` (card T-05 in the template); `v1.0.0` is still used by addadi and works unchanged |
| `Flutter-App-Template` | template repository for new apps: caller workflow, layered Dart skeleton, `tool/ci_android.sh`, `tool/rename_app.sh`, `docs/RECIPES.md`, and the `.ops/` execution layer | **v2 merged to `main` on 2026-11-27** (PR #4, merge commit `444128d`); its build caller pins gateway `v1.1.1`, its ops caller pins `v1.3.1`. Tested end to end through a throw-away repository: renamed, CI green (analyze, tests, release APK), and the APK ran on the owner's phone (launcher label and first screen) |
| `addadi` | the first real app (Ɛaddady / عَدّادي): reference implementation of everything | Phase 1 + 2 finished, merged, tag `phase2-paused-2026-11-16`, last code commit `5520f0b`, installed and approved by the owner |

## الموجة السابقة — طبقة التنسيق متعددة المقاعد (v1.2.0 → v1.3.1)

**Why:** the owner runs several free AI agents from a phone and needs them to work on one Flutter project without losing work when a seat runs out of credits mid-task, and without two agents writing incompatible features. Three separate brain-storms (phases vs vertical slices vs cards) were reconciled into one design: cards own the work, the ledger owns the order, the CI owns the judgement, the owner owns the merge.

**The seats are anonymous.** `assets/seats.json` holds ids only — `seatA` … `seatL`. No model names, no tiers, no roles, no capability ranking in the repository; the registry order *is* the failover order and the owner keeps the seat-to-model map outside the repository.

**What the gateway holds now:**
- `.skills/agent-orchestration/` — the protocol (`SKILL.md`), the seat registry (`assets/seats.json`: anonymous ids in failover order), the templates (card, plan, frozen list, readme) and four scripts: `ops_ledger.py` (the queue from the cards), `ops_gate.py` (task id, lane, frozen paths, card update, state word), `seat_route.py` (failover: next seat + the exact line to paste + the resume instruction), `init_ops.py` (create `.ops/` in an app repo).
- `.github/workflows/ops-gate.yml` and `ops-ledger.yml` — reusable workflows an app repository calls; `ops-selftest.yml` runs the layer on every PR that touches it.
- `docs/ORCHESTRATION.md` — the owner-facing protocol (Arabic first): anonymous seats, coordination, the quota-death protocol, the daily loop.
- `fixtures/ops/` — a fake app and the self-test (`bash fixtures/ops/run_tests.sh`).

**وصف تاريخي لقالب التطبيق في تلك الموجة:** كان مستودع التطبيق يحمل `.ops/` و`.github/workflows/ops.yml`. فرع القالب الحالي يجعل إعداد Ops اختياريًا؛ لم يُدمج هذا التغيير بعد. حالة التطبيق وذاكرته تبقيان في مستودع التطبيق.

**Evidence:**
- The self-test reports **33 passed, 0 failed** locally (python 3.11); the `Ops self-test` workflow on the gateway PR is **green**. The language-ratio and tool self-tests live in the template's `Script check` job (its own 32-check self-test).
- Cross-repo: the template PR #11 ran the reusable gate from a second repository → **green**; its `Build APK` → **green** (`APK ready`, analyze=ran, tests=ran, 42M).
- Negative proof: the template probe PR #12 (closed, branch deleted) touched a file outside the lane of T-01 and was **rejected**: `files outside the lane of T-01: docs/RECIPES.md`.
- **Defect found by the merge and fixed:** the first ledger job tried to commit `LEDGER.md` to `main` and was rejected with `GH006: Protected branch update failed` — the owner repositories protect their default branch. The ledger is now published on its own branch (`ops-ledger`), one commit per run, never force-pushed; the cards stay the source of truth.

**Not verified:** no real app has run a card yet (that is task T-02) and the queue was never read on the owner's phone; everything above was verified from the CI side.

**Wave closed (2026-12-04 15:04 UTC):** the owner merged the gateway PR #28 (`f779cc8d`) and the template PR #13 (`803ae46d`). The `main` tree now equals the `v1.2.0` tag tree (`f5efd3dae78c`), the template's `ops.yml` pins `@v1.2.0` in both `uses:` lines and both `gateway_ref` inputs, and the `Ops` job on the template's `main` is green: the ledger was regenerated and published on the `ops-ledger` branch (tip `daa79404`), now showing **T-01 done** and **T-02 READY**. Both merged branches were deleted; the gateway has only `main` again, the template keeps `ops-ledger` (generated) and the owner's `agent/dola-http-probe`.

**Resume point:** run task T-02 end to end in a real app (architect card → worker seat → gate → merge → the ledger regenerates) and record the run ids here.

## The owner and how they work (do not re-ask)
Not a programmer; works from a phone with free GitHub accounts; speaks Arabic (Egyptian) with English technical terms; wants a green build, the **commit number**, and the APK from the run page to install by hand, then replies with feedback. Wants honesty (never "done" without evidence). The owner provides a GitHub token in the chat when work needs it (never store it anywhere; it is only used as a transient header). A family member once merged a PR by tapping the phone: before assuming who did something, check `merged_by` and the issue events through the API.

## How to start working (any conversation)
Update the header date on every edit — the same "docs not older than code" rule the audit enforces on apps applies to these docs.
1. Sandbox reset? Run `GH_TOKEN=... bash .skills/engineer-in-charge/scripts/setup_sandbox.sh moamenessamseja-web/Flutter-Android-Build ...` (it recreates tools and clones). **Commit and push early**: the sandbox was reset once mid-work and unpushed changes in `/tmp` and `/home/claude` were lost.
2. Read `harness-tools.md` section 8 (measured facts about the chat sandbox: `/bin/sh` is dash, 300 s per command, blocked hosts, no Flutter SDK).
3. Work on a branch, open a PR, wait with `gh_ci.sh wait <branch>`, read with `gh_ci.sh result <branch>`; merge only when the owner says so (exception: the owner has explicitly delegated closing a project).
4. Gateway changes follow the upgrade process in `README.md` section 7: branch → `Smoke test` green → merge → new tag → one app first.
5. Pure-Dart logic can be tested without Flutter: `python3 .skills/engineer-in-charge/scripts/pure_dart_tests.py <project>`.

## Verified vs not verified (honest)
Verified on GitHub Actions: the reusable workflow (debug/release, scaffold generation, analyze, test, APK, failure diagnostics), fixed debug signing (same signer across runs, asserted in the smoke test), the PR method check (three paths), cross-repository calls with a pinned tag, template-generated repositories building green, the HTTP-only profile end to end, the `gh_ci.sh` fixes (stale `head_sha`, `result`, hints), notifications/tariff/language/export compiled and tested in CI (addadi).
**Not verified:** installing/running on a device beyond what the owner reported (addadi Phase 1 fully; Phase 2 approved overall without per-feature results), downloading Actions artifacts and logs from the authoring sandbox (blob hosts are blocked there), release signing with a private key (not built), the two failure paths `android_scaffold: never` and an invalid package name are verified manually only, `share_plus`/`flutter_local_notifications` behaviour on the phone, any harness other than Claude.

## Rules that proved themselves
Fix the signals before adding enforcement; every claim states its evidence level (read < sanity < CI < artifact < device); dry-run native-injection scripts on a mock project before CI; keep logic pure and behind interfaces so it can be tested without a device; never merge unasked; never put a token anywhere but a transient header.

## Completion ledger — v1.1.1 wave (resume point, 2026-11-29)

Reconstructed by the resume agent (GLM, **HTTP-only REST mode** — Python `requests` sandbox, no bash/git) after the Qwen session died mid-work from credit exhaustion. Remote state is the only truth; every line was re-verified through the API on 2026-11-29 ~03:15–03:35 UTC. The sandbox reset twice during reconstruction (reads only at those points — nothing lost); push-early discipline confirmed.

### Work items (state | evidence | timestamp)
| Item | State | Evidence | When |
|---|---|---|---|
| W1 C3+C4+D4 audit hardening (GW#16) | DONE | merged `e8294d2`; smoke run [46120691269](https://github.com/moamenessamseja-web/Flutter-Android-Build/actions/runs/46120691269) — all 7 jobs green incl. release path + Signing assertions | merge 2026-11-28T13:35:37Z |
| W2 C6 script robustness (GW#18) | DONE | merged head `b57eaa6`; scratch tests **17/17 PASS** recorded in PR body; no CI at head (opened before D4 widened smoke paths) | merge 2026-11-28T13:35:44Z |
| W3 D1a full transitive deps (GW#19) | DONE | merged `720c5d9`; smoke [46120996898](https://github.com/moamenessamseja-web/Flutter-Android-Build/actions/runs/46120996898) green; live `all:` annotation (27 packages) in zz-v111-probe run 46150530571 | merge 2026-11-28T13:31:42Z |
| W4 D1b reusable lockfile (GW#20) | DONE | merged `a0d48fe`; smoke [46121079495] + drift [46121079540] green; `.github/workflows/lockfile.yml` on main (`workflow_call`, `contents: write`, refuses main) | merge 2026-11-28T13:36:08Z |
| W5 D5 dependabot (GW#21) | DONE | merged `ec2c97b`; `.github/dependabot.yml` on main (github-actions, monthly, grouped); config-only; Dependabot update run [46150450501] green on main | merge 2026-11-28T13:36:15Z |
| W6 B1 flutter_lints (TPL#6) | DONE | head `a307181`: `dart:io` removed, `library;` added, `flutter_lints 6.0.0` + `analysis_options.yaml` committed; android GREEN run [46149998416]; method RED **expected** (v1.1.0 pin); enforcement proof reused RED run [46120936424] (unused_import fatal) | verified 2026-11-29 |
| W7 tag v1.1.1 | DONE | tag = main HEAD `afbe856` (compare identical, ahead 0); GitHub Release published | 2026-11-28 |
| W7 one-app-first probe | DONE | zz-v111-probe PR#1 head `6836509`, run [46150530571] android+method GREEN, method **bootstrap notice** (C1 live) | 2026-11-28T13:37Z |
| W7 template pin v1.1.1 (TPL#7) | DONE | head `8fc776e`, run [46150592536] ALL GREEN incl. method bootstrap notice | verified 2026-11-29 |
| W7 gateway ready-file pin | DONE | branch `agent/pin-v111-template-copy` @ `65ef773` (orphan push, +3-3 pin bump). **BLOCKED**: drift-check diffs against template **main**, which still pins v1.1.0 until TPL#7 merges. Open PR only AFTER owner merges TPL#7 | verified 2026-11-29 |
| W7 D1b executable acceptance | DONE (probe) | zz-lock-probe: dispatch run [46150685505] SUCCESS → bot commit `4b184e0` (github-actions[bot], `chore(ci): commit pubspec.lock`); main-refusal guard run [46150687874] FAILED "refuses to run on main"; build at bot HEAD run [46150925896] android GREEN (method RED expected, v1.1.0 probe caller); lock publicly readable **without auth** (API 200, 5721 bytes) | verified 2026-11-29 |
| W7 template dispatcher (TPL#8) | DONE | head `4a83ae8`, dispatcher `@v1.1.1` (`workflow_dispatch`, `contents: write`); android GREEN run [46150598130], method RED expected | verified 2026-11-29 |
| W8 hygiene + docs | DONE | GW merged branches already deleted; TPL branches kept until merges; zz-c1-probe 3 PRs closed, repo NOT archived (owner); probe evidence snapshotted below; BACKLOG/JOURNEY/harness updates in this PR | 2026-11-29 |
| W9 owner briefs | DONE (prepared) | D3/D2/D6 briefs in the session report; decisions remain with the owner | 2026-11-29 |

### Probe evidence snapshots
**zz-c1-probe (C1 three-case, 2026-11-28):** fresh→GREEN PR#1 head `62c2061` run 46120507349; vague→RED PR#2 head `36d214e` run 46120630886 (`ERROR: implementation.md item uses a non-standard status: | probe item | Done |`); memory-deletion→RED PR#3 head `f4c6396` run 46120667247 (`agent memory deleted in this PR (.agent/IMPLEMENTATION_STATE.md present in base, absent in head)`). A twin run 46120667922 at the same head took the bootstrap path (notice) — recorded honestly; the deletion guard fired in 46120667247. All 3 PRs closed unmerged; repo awaiting OWNER archive (never delete).

**zz-v111-probe (rollout acceptance):** PR#1 head `6836509`, run 46150530571 — android GREEN (`APK ready` com.moamen.app_template, 42M, analyze=ran tests=ran, signer `13696660…`), method GREEN with bootstrap notice; `Resolved dependencies` lists all 27 transitive packages (D1a live).

**zz-lock-probe (D1b acceptance):** PR#1 merged (dispatcher setup; its build 46150645792 method RED expected at v1.1.0). Branch dispatch 46150685505 SUCCESS → bot lock commit `4b184e0` at PR#2 HEAD; main dispatch 46150687874 refused (guard); build 46150925896 android GREEN at bot HEAD. Pub cache: workflow uses `subosito/flutter-action@v2` `pub-cache: true`, default key `flutter-pub-:os:-:channel:-:version:-:arch:-:hash:` (read-level evidence; exact `:hash:` source not log-verified — blob hosts blocked in this sandbox).

### Reconstruction notes (R1–R15)
- All gateway PRs #13–#21 MERGED (`merged_by` `moamenessamseja-web` — owner login; the agent PAT shares it). Template #5 merged; #6/#7/#8 open.
- Orphan branch (R3): gateway `agent/pin-v111-template-copy` — pushed without PR by the dead session; it is the prepared ready-file pin, kept deliberately (see W7).
- New probes (R13): zz-v111-probe, zz-lock-probe — live; owner archives after review.
- Docs (R14) were stale (tag v1.1.0, no ledger, harness rows empty) — corrected in this PR.
- Orphaned runs (R15): zz-lock-probe 46150638757 cancelled (push main), 46150645792 failure (expected). Noted, not chased.

### Resume-agent session actions (2026-11-29, GLM HTTP-only)
- Reconstructed R1–R15 via API; wrote this ledger + probe snapshots; updated BACKLOG (done-with-evidence), JOURNEY (§6 handoff), harness §7 (Qwen partial + GLM measured rows). PR [#22](https://github.com/moamenessamseja-web/Flutter-Android-Build/pull/22), branch `agent/v111-wave-ledger`, commits `9d37b50` (ledger) · `9779140` (BACKLOG) · `0117bef` (JOURNEY) · `f754b70` (harness).
- Dispatched **Smoke test on main** to certify the integrated tag content (GW#18 scripts had merged without a CI signal): run [46220468756](https://github.com/moamenessamseja-web/Flutter-Android-Build/actions/runs/46220468756) at head `afbe856` (= tag v1.1.1) — **all 7 jobs GREEN** incl. Release path + Signing assertions. No new proof cycles burned elsewhere (B1 reused RED 46120936424).
- Sandbox reset three times this session; every step was pushed before the next — nothing lost.
- **Not done (owner-gated):** TPL#6/#7/#8 merges; gateway ready-file PR (branch prepared, drift needs template main pinned first); probe archiving; D3/D2/D6 decisions.

### Wave finalized (2026-11-29 ~05:40 UTC — owner merges + resume agent)
Owner merged TPL#6 (`445f96b`), TPL#7 (`e8107c4`), TPL#8 (`8c8f4af`); template `main` (`8c8f4af`) now has flutter_lints + analysis_options + dispatcher, caller pinned `v1.1.1`. Integrated template-main build GREEN: run [46222638605](https://github.com/moamenessamseja-web/Flutter-App-Template/actions/runs/46222638605) (android success; method skipped on push by design).
Resume agent then: opened ready-file PR [#23](https://github.com/moamenessamseja-web/Flutter-Android-Build/pull/23) from the prepared orphan branch → **drift-check GREEN** run [46230008742] → merged (`54450d4`); gateway ready-file on main now `v1.1.1` (in sync with template). Deleted all merged branches — **both repos have only `main`**.
**D1b acceptance on the template's own dispatcher:** throwaway branch dispatch run [46230070669] SUCCESS → bot commit `e51564b` (github-actions[bot], `chore(ci): commit pubspec.lock`, 6181 bytes); main-refusal guard run [46230072961] FAILED "refuses to run on main"; throwaway branch deleted.
Probes archived by owner: zz-c1-probe ✓, zz-lock-probe ✓. **zz-v111-probe still NOT archived** (owner pending). Tag `v1.1.1` unchanged (`afbe856`, immutable).

### Exact resume points (if this session dies)
1. **OWNER**: merge TPL#6 → TPL#7 → TPL#8 (template-main rule; order recommended in TPL#7 body).
2. **THEN agent**: open PR from existing gateway branch `agent/pin-v111-template-copy` (ready-file pin v1.1.1) → drift-check must be GREEN (template main now v1.1.1) → merge. Never widen the drift allowlist. (Ledger/docs PR #22 already merged to main.)
3. **THEN agent**: delete merged branches (TPL `agent/flutter-lints`, `agent/pin-v111`, `agent/lockfile-dispatcher`; GW `agent/pin-v111-template-copy`).
4. **OWNER**: archive zz-c1-probe, zz-v111-probe, zz-lock-probe (never delete).
5. **OWNER decisions**: D3 branch protection taps, D2 release signing, D6 per-ABI (briefs in the session report).

## Housekeeping evidence (2026-11-28)
- A1: deleted the 12 gateway and 4 template merged branches after re-checking each head against a merged PR through the API; both repos now have only `main`.
- A2: `zz-tpl-e2e` run [45966298363](https://github.com/moamenessamseja-web/zz-tpl-e2e/actions/runs/45966298363) (2026-11-27, commit `8af143decec622d17d58874529218a35696687c2`) was green. `Resolved dependencies`: shared_preferences 2.5.6, shared_preferences_android 2.5.5, 63 packages. `APK ready`: package com.example.tpl_e2e, app-release.apk 43M, APK SHA-256 `2ae75ba806c65879fae137240e7e674d0a1181933373fa54dea67b2b983e90e0`, signer SHA-256 `136966601854d1bd1397841d7d5ef10f1145bd8ac71c49f8ac6812857f136233`. Owner authorized archiving (never deleting) the evidence repo; archive status is recorded in JOURNEY once executed.
- Owner decisions this session: D2 real release signing deferred; D3 branch protection deferred (instructions prepared); D6 keep the single fat APK artifact.


## Wave 2026-12-08 — anonymous seats + Arabic language policy (merged, `v1.3.0` tagged)
- Gateway PR #30 (`agent/seatA/ops-v2-language`, merge `b64ffb8`): router v2 (anonymous seat ids, registry order = failover order, Arabic paste prompt, legacy v1 fallback), ledger without tiers, Arabic ops templates, `LANGUAGE_POLICY.md`, `README.ar.md`, HTTP_ONLY shortened 95→31 lines, TMPDIR-safe clone paths. Self-test: **33/33 green**.
- Template PR #14 (`agent/seatA/T-03`): language policy + Script check job, anonymous seats, rename resets `.ops/`, tool self-test (32/32 local), Arabic README, security gitignore, MIT, ValueNotifier recipe, strings coverage test, Lockfile dispatched (pubspec.lock).
- Merge order honoured: template #14 first, then the gateway PR (drift-check compares `.agent/HTTP_ONLY.md` byte-for-byte with template main). Tag `v1.3.0` on `b64ffb8`; template card T-04 (PR #17) moved `ops.yml` to `v1.3.0`; the build-apk pin stayed `v1.1.1` with the gateway template copy.
- Three commits landed on `main` after the tag without a PR (`5f4f40d`, `46a2278`, `41a8266`); they touch only the skill and the seat registry, and `v1.3.1` now carries them.

## Wave 2026-12-09 — documentation sync + `v1.3.1` (this PR)
The audit of 9 December found the code ahead of its own docs: the protocol still showed the old model/role table, `STATUS`/`README` still named `v1.2.0`, and `main` was three commits ahead of the last tag. This wave is documentation only — no workflow, no script, no behaviour change.
- `docs/ORCHESTRATION.md`: section 2 rewritten as **anonymous seats** (ids in failover order, probe-before-trust rule, the owner's map stays outside the repository); footer moved to `v1.3.1`.
- `docs/STATUS.md` (this file) and `docs/BACKLOG.md` re-dated and re-numbered to `v1.3.1`; the self-test count corrected 31 → **33**.
- `README.md`: ops caller pin `v1.3.1`, self-test count 33, the orchestration row describes anonymous seats.
- `.skills/agent-orchestration/SKILL.md` + the two reusable workflows: the header examples and the private-map sentence corrected (`@v1.3.1`, map outside the repo).
- Tag `v1.3.1` on the merged `main`; merged branches `agent/seatA/ops-v2-language` and `docs/ops-wave-merged` deleted after confirming both heads are reachable from `main`.
- Template side: card T-05 moves `ops.yml` to `v1.3.1` and corrects the `AGENTS.md` pin sentence; branches `agent/seatA/T-03` and `agent/seatA/T-04` (both merged) deleted.
- **Not changed on purpose:** the build caller pin (`v1.1.1`), `HTTP_ONLY.md` (drift byte-check), `frozen.txt`, and the scripts.
