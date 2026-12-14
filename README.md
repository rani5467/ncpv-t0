# NCPV – Kit T0 (اختبار الجدوى خلال يوم واحد)

يجيب على سؤال واحد: **هل يتنبأ Batfish بتصفية iptables ويتغيّر تنبؤه عندما يتغيّر السلوك الفعلي؟**

## المتطلبات
- لينكس + صلاحيات root: `iproute2`, `iptables`, `python3`, `python3-yaml`
- لجزء Batfish: Docker و`pip install pybatfish pyyaml`

## الخطوات
1. **المختبر الحي (لا يحتاج صور أجهزة ولا GNS3):**
   `sudo ./t0.sh live` → ينتج `out/live_{router,host}_{correct,faulty}.json`
2. **تشغيل Batfish** (حسب وثائقه الرسمية):
   `docker run --name batfish -v batfish-data:/data -p 8888:8888 -p 9997:9997 -p 9996:9996 batfish/allinone`
3. **التنبؤ:** `./t0.sh predict` → ينشئ `snapshots/` ويكتب `out/predict_*.json`
4. **الحكم:** `./t0.sh verdict`

## كيف تقرؤون النتيجة
- `A_control` يجب أن يتنبأ ALLOW لكل شيء (لا مرشحات). إن لم يفعل فهناك خطأ في التحليل.
- `FLIP TEST: PASS` لترميز معيّن = Batfish ينمذج هذا النوع من التصفية → يصلح أساساً للمشروع.
- قبل الثقة بأي لقطة: راجعوا `parse problems` و`init issues` في خرج `predict.py`.

- اختبار A-B-A: الحالة الصحيحة ← الخاطئة ← الصحيحة مجدداً. يجب أن يعود التنبؤ والواقع إلى النتيجة الأولى.

## الأمان قبل `sudo` (راجعوا `lab/lab.sh` بأنفسكم)
- يعمل فقط على namespaces تبدأ بـ `t0_` وواجهات veth تبدأ بـ `t0h_`/`t0r_`، ولا يمس iptables أو المسارات الخاصة بجهازكم.
- `./lab/lab.sh down` يحذف تلك الـ namespaces فقط. تحققوا بـ `ip netns list` أنه لا يوجد عندكم شيء بهذه الأسماء.
- `probe.py` يفتح منافذ TCP/UDP داخل الـ namespaces فقط ولا يستمع على جهازكم.

## الملفات
- `flows.yaml` مصدر الحقيقة: التدفقات والسياسة المتوقعة (يستعمله المحلل والمختبر معاً).
- `rules/*` ملفات iptables-save: **نفسها** تُحلَّل في Batfish وتُطبَّق في المختبر.
- `examples/` نتائج حقيقية للمختبر الحي (من تشغيلي له)، وليست نتائج Batfish.

## حدود هذا الكيت (بصراحة)
- لم أستطع تشغيل Batfish في بيئتي (Docker وMaven محجوبان)، فخطوتا 3 و4 **غير مُجرَّبتين**.
- صيغة `r1.cfg` (Cumulus) واستدعاءات `traceroute` كُتبت من الوثائق ولم تُختبر على خادم.
  إن ظهر خطأ فعدّلوا السكربت؛ فشل الترميز نتيجة T0 مشروعة.
