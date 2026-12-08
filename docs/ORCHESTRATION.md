# ORCHESTRATION - تشغيل عدة ايجنتات على مشروع واحد

> **GitHub هو الناقل الوحيد. الـ CI هو القاضي. انت الناقل الرفيع. كل ايجنت بدون ذاكرة - الذاكرة في الريبو.**

الملف ده نسخة المالك من `.skills/agent-orchestration/` (النسخة الكاملة بالإنجليزي).

---

## 1. المبدأ

الإجنتات تطبيقات منفصلة: ما فيهاش محادثة مباشرة بينها. كل تنسيق يمر من **ملفات في مستودع واحد**:

- **PLAN.md** = خطة المعماري.
- **tasks/T-xx.md** = البطاقة. البطاقة **هي** الطلب: مهمة واحدة = PR واحد = جلسة مجانية واحدة.
- **LEDGER.md** = الطابور. **CI بيكتبه وحده**، انت ما بتكتبوش بيده.Branch واحد موجود بسبب إن الـ default branch محمي (protected) والـ CI مش قادر يدفع عليه (`GH006`) - فالـ ledger بينزل على فرع `ops-ledger` خاص بيه، ولينك واحد ثابت:
  `https://raw.githubusercontent.com/<owner>/<app>/ops-ledger/.ops/LEDGER.md`
- **frozen.txt** = المسارات المجمّدة (الـ spine والـ contracts) اللي محدش يمسّها غير بطاقة تملكها.
- **seats.json** = معرّفات المقاعد المجهولة بترتيب المحاولات؛ المالك وحده يعرف أي نموذج خلف كل معرّف.
- **SEAT_FAILURES.log** = مين مات وإمتى وليه، عشان الراوتر يتخطاه.

**مبدأ صارم**: ما فيش ايجنت يحكي لإيجنت. وانت تلصق سطر واحد بس في كل مرة.

## 2. الأدوار (حسب القدرة مش حسب الماركة)

| المقعد | التiers | المطلوب | يكتب إيه | الممنوع |
|---|---|---|---|---|
| **ARCHITECT** (مخطط) | C - قراءة فقط | سياق طويل | PLAN + بطاقات (نص) | ما ينفّذش، ما يدفعش، ما يمسّش الريبو |
| **WORKER** (منفذ) | A - bash+git | ياخد بطاقة واحدة | ملفاته في الـ lane فقط | ما يلمسش frozen، ما يدمجش |
| **REVIEWER** (ناقد) | C - قراءة فقط | **موديل مختلف** عن المنفذ | حكم: APPROVE / REJECT | ما يصلحش الكود بنفسه |
| **REGISTRAR** (مسجل) | CI | - | **LEDGER.md** بس | ما حدش تاني |
| **OWNER** (انت) | تليفون | - | merge + قرارات الهوية والمفاتيح | ما تعملش Implementation بنفسك |

الربط بالمقاعد المتاحة عندك (في `seats.json`):

| الدور | السلسلة (الأول أولاً) |
|---|---|
| معماري | Gemini → DeepSeek → Luna 6 → Grok (كلهم قراءة فقط - ده ميزة مش عيب) |
| عامل | Sonnet 5.5 → MiniMax M3 → Qwen4Max → Dola |
| عامل واجهات | Qwen4Max → Sonnet 5.5 → Dola → MiniMax M3 |
| عامل منطق | MiniMax M3 → Sonnet 5.5 → Qwen4Max → Grok |
| مختبِر | Dola → Sonnet 5.5 → Accio → Qwen4Max |
| ناقد | Grok → Gemini → DeepSeek → Qwen4Max |
| باحث | Manus → Grok → Dola → Kimi (Kimi احتياطي بس - دايمًا مشغول) |

**قاعدة القياس قبل الثقة**: أي مقعد مش متmeasured (Grok, Gemini, DeepSeek, Luna, Manus, Accio, Kimi) ياخد **probe task**
اول: اعمل branch + commit لملف واحد + PR. اللي ينجح يدخل السلسلة، واللي يفشل يفضل بره.

## 3. آلية التنسيق: الملف مش الكلام

كل بطاقة فيها: الهدف · النطاق · **الملفات اللي تملكها (lane)** · **اللي ما تلمسوش** · معايير قبول قابلة للتحقق ·
خطوات · **بروتوكول استئناف** · صيغة التقرير.

- **lane**: ملف واحد أو شجرة مجلد. مهمتين متوازيتين = lane متقاطعة = مرفوضة من الـ CI.
- **frozen**: الـ spine والـ contracts. تغييرهم = بطاقة تانية تملكهم.
- **البطاقة بتتحدث في نفس الـ PR** - أي PR ما يحدّثش بطاقته بيفشل من الـ gate.

الـ CI بيفرض ده آليًا (`ops-gate.yml`): task id موجود، كل ملف داخل الـ lane، مفيش frozen اتمسّ، البطاقة اتحدثت،
وكلمة الحالة صحيحة.

## 4. Solving: "الليمت يخلص في النص"

| القاعدة | التنفيذ |
|---|---|
| المهمة صغيرة | بطاقة = PR = **دورتي CI كحد أقصى** = جلسة مجانية واحدة. أكبر من كده المعماري يقسمها |
| Checkpoint | push بعد كل خطوة ذات معنى (wip commits). الـ branch نفسه هو الـ checkpoint |
| الذاكرة في البطاقة | `resume_hint` + `state: in_progress` بيتكتبوا في نفس الـ PR |
| أي مقعد يكمّل | البطاقة مش مرتبطة بموديل. الصقها لمقعد تاني + سطر الاستئناف |
| ما نضيعش رصيد مرتين | الراوتر يتخطى المقعد اللي لسه في فترة التهدئة (daily = 24 ساعة، 429 = 30 دقيقة، timeout = 15 دقيقة) |
| انت مش بتعمل الصيانة | `seat_route.py` بيطبع المقعد الجاي والسطر اللي تلصقه بالظبط |

**الأمر** (لما مقعد يموت):
```
python3 <gateway>/.skills/agent-orchestration/scripts/seat_route.py \
  --task T-07 --seat seatB --failure daily --record
```

بيطبع: **المقعد الجاي + السطر الجاهز للصق + سطر الاستئناف**. الشغلPrevious موجود في آخر commit - مش هيتعاد.

## 5. الحلقة اليومية (من التليفون)

1. افتح الـ ledger (الـ link الثابت فوق، أو `.ops/LEDGER.md` في الريبو) → جدول READY.
2. شغّل الراوتر واختار المهمة → الصق السطر في تطبيق المقعد.
3. المقعد بيشتغل، يعمل branch، يدفع، يفتح PR، ويحدّث بطاقته.
4. الـ CI بيشوف: lane ✓ frozen ✓ البطاقة ✓ البناء أخضر ✓ → الـ LEDGER اتولّد تاني.
5. انت تعمل merge بضغطة → مهمة جديدة تظهر READY.

**التوازي**: مهمتين كتابة كحد أقصى، وبـ lanes مختلفة بس. المراجعات أكتر من التنفيذ. القيد الحقيقي هو انتباهك.

## 6. الملفات

```
.ops/
  PLAN.md                 # خطة الموجة (المعماري)
  tasks/T-xx.md           # البطاقة = الطلب = الـ PR = الجلسة
  LEDGER.md               # طابور التنفيذ (CI بس)
  seats.json              # المقاعد المجهولة بترتيب التخطي
  frozen.txt              # المسارات المجمّدة
  SEAT_FAILURES.log       # مين مات وإمتى وليه
```

## 7. الأوامر

```
# شوف الطابور
python3 <gateway>/.skills/agent-orchestration/scripts/ops_ledger.py --repo .

# اتولّد الـ ledger (CI بيعمل ده بعد كل merge)
python3 <gateway>/.skills/agent-orchestration/scripts/ops_ledger.py --repo . --write

# الراوتر: اختار المقعد + اطبع السطر
python3 <gateway>/.skills/agent-orchestration/scripts/seat_route.py --task T-07

# ابدأ الطبقة في مشروع جديد
python3 <gateway>/.skills/agent-orchestration/scripts/init_ops.py --repo . --project "App Name"

# اختبار الطبقة كلها
bash <gateway>/fixtures/ops/run_tests.sh
```

## 8. ممنوع

- ما تلصقش "phase" - الصق مهمة واحدة.
- ما تكتبش الـ LEDGER بإيدك.
- ما تشغّلش 3 مهام كتابة متوازية.
- ما تدمجش من غير CI أخضر + معايير قبول متحقق.
- ما تخليش ايجنت يكلم ايجنت.

---

## English summary

One bus, one judge, one router: the repository carries every message, GitHub Actions decides, the owner pastes one line
per task and merges. A task is a card (`.ops/tasks/T-xx.md`) that is at the same time the prompt, the PR and the session.
The card declares the lane (the only files it may write) and the frozen paths it must not touch, so two agents never
collide and the features stay compatible.

When a seat runs out of credits mid-task, nothing is lost: the branch holds the wip commits, the card holds the
`resume_hint`, and `seat_route.py` picks the next seat in the registry order (skipping the ones still cooling down) and prints the
exact line to paste plus the resume instruction.

Full protocol: `.skills/agent-orchestration/SKILL.md`.

Released as `v1.2.0` (the gateway). The ops caller in the app repository pins that tag: `uses: .../ops-gate.yml@v1.2.0`
and its `gateway_ref` input move together.
