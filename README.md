# reel-studio-ar — ريلز عربي بكابشنز سليمة

أداة مفتوحة المصدر بتاخد **نص** وتطلّع **ريل عمودي ١٠٨٠×١٩٢٠** جاهز للنشر:
صوت مصري طبيعي + كابشنز عربية محروقة (حروف موصولة صح) + تجميع مشاهد + تصدير H.264 بمستوى صوت -14 LUFS.

**مش مولّد فيديو بالذكاء الاصطناعي.** هي طبقة التجميع اللي بتحوّل سكربتك لحلقة كاملة، وتقدر تدخّل فيها مقاطع مولّدة من أي أداة تانية (Google Flow / Veo / Runway) أو صور ثابتة بحركة.

Open-source tool that turns an Arabic script into a ready-to-post vertical reel:
Egyptian-Arabic neural voiceover, correctly shaped burned-in Arabic captions, scene assembly,
H.264 export at -14 LUFS. It is not a generative video model — it is the assembly layer that
takes clips from Flow/Veo/Runway (or still images) and finishes the episode.

---

## ليه الأداة دي

أغلب أدوات المونتاج والمكتبات (ffmpeg drawtext, MoviePy, إلخ) بتقطّع الحروف العربية،
لأنها بترسم كل حرف لوحده من غير وصل ولا اتجاه. هنا الرسم بيحصل في **Chrome** (نفس محرّك المتصفح)،
فالحروف بتتوصل والاتجاه بيتظبط، والكابشن بيطلع مقروء على الموبايل.

## المتطلبات

- Python 3.9+
- `ffmpeg` و `ffprobe`
- Chrome أو Chromium (بيتستخدم في رسم الكابشنز)
- نت عند التوليد بس (الصوت من Microsoft Edge neural TTS، مجاني ومفيش API key)

```bash
pip install -r requirements.txt
python -m reelstudio doctor     # يتأكد إن كل حاجة متسطّبة
```

## شكل الناتج

![مثال: كابشن عربي محروق على خلفية البراند](docs/preview.jpg)

## البداية السريعة

```bash
python -m reelstudio build examples/kursi/episode.json -o kursi.mp4
```

## شكل ملف الحلقة (episode.json)

```json
{
  "title": "كرسي الهدوم",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "brand": {
    "bg": "#F2E7D5",
    "bg_alt": "#E8D8BE",
    "ink": "#4A2E1B",
    "accent": "#C9A227",
    "card_bg": "rgba(255,250,240,.94)",
    "font_file": "assets/fonts/Cairo.ttf",
    "font_family": "Cairo",
    "font_size": 76,
    "card_bottom": 430,
    "watermark": "ARCH AMIRA DESIGNS"
  },
  "voice": {
    "voice": "ar-EG-SalmaNeural",
    "rate": "+8%",
    "gap": 0.14,
    "tail": 0.4
  },
  "music": null,
  "scenes": [
    { "text": "واحد: افصلي اللي بتلبسيه" },
    { "text": "وعلقيه او طبقيه ف مكانه.", "media": "clips/shot-01.mp4", "motion": "zoom-in" },
    { "text": "وانا رجعت فاضي.", "media": "stills/chair.jpg", "motion": "zoom-out" }
  ]
}
```

| الحقل | معناه |
| --- | --- |
| `scenes[].text` | السطر اللي بيتقال وبيتعرض ككابشن. سطر واحد لكل مشهد = إيقاع أوضح. |
| `scenes[].media` | اختياري: مقطع فيديو أو صورة. لو مش موجود، بيتولّد خلفية براند متحركة. |
| `scenes[].motion` | `zoom-in` (افتراضي) / `zoom-out` / `pan-up` / `still` |
| `scenes[].hold` | ثواني زيادة المشهد يفضل واقف فيها بعد الكلام |
| `voice.voice` | `ar-EG-SalmaNeural` (بنت، مصري) / `ar-EG-ShakirNeural` (ولد، مصري) / أي صوت تاني من Edge |
| `voice.rate` | سرعة الكلام، مثال `+8%` |
| `voice.gap` | سكوت بين المشاهد |
| `brand.*` | ألوان البراند، الخط، حجم الكابشن، مكانه، والعلامة المائية |

## الأصوات (voice presets)

كل الأصوات دي شغالة من غير حساب ولا مفتاح ولا فلوس:

| preset | الصوت | الطابع |
| --- | --- | --- |
| `salma-warm` (الافتراضي) | ar-EG-SalmaNeural | مصري، هادي ودافي، معدّل EQ وروم |
| `salma-close` | ar-EG-SalmaNeural | أقرب وأهدى، روم أكبر |
| `salma` | ar-EG-SalmaNeural | الصوت الخام من غير معالجة |
| `ava` | en-US-AvaMultilingualNeural | بروسودي طبيعي أكتر، لكن النبرة مش مصرية خالص |
| `emma` | en-US-EmmaMultilingualNeural | أخف وأسرع |

تحطي الاسم في `voice.preset` في ملف الحلقة، وتقدري تزوّدي `rate` و`pitch` فوقه.

## شكل الكابشن

`brand.card_style`:

- `clean` (الافتراضي): النص كبير في وسط الشاشة على خلفية البراند، وشريط تقدّم ذهبي رفيع تحته. مفيش بوكس أبيض ولا لابل ولا كاونتر.
- `card`: الكابشن جوّا كارت كريمي، مع علامة مائية وكاونتر اختياريين.

## اللي بتعمله

1. **صوت**: كل سطر بيتولّد لوحده، وبعدين بيتقص السكوت الزايد من أوله وآخره.
2. **كابشن**: كل مشهد بيتحول لصورة PNG شفافة ١٠٨٠×١٩٢٠ فيها الكارت + إطار ذهبي + شريط تقدّم.
3. **خلفية**: مقطع فيديو (بيتكرر ويتقص) أو صورة (حركة كين برنز) أو خلفية براند مولّدة.
4. **تجميع**: ffmpeg بيركّب المشاهد، بيحط الصوت على التايم لاين، بيعمل loudness normalization لـ -14 LUFS، وبيصدّر H.264 yuv420p.

## اللي مش بتعمله

- مش بتولّد شخصية 3D ولا فيديو من الصفر — دي محتاجة موديل زي Veo.
- مفيش مزامنة شفايف (lip-sync) ومفيش كلونينج لصوتك.
- مفيش رفع تلقائي على تيك توك أو انستجرام.

## هيكل المشروع

```
reelstudio/
  cli.py        واجهة الأوامر
  episode.py    قراءة ملف الحلقة والافتراضيات
  tts.py        الصوت (edge-tts) + قص السكوت
  render.py     HTML → PNG بـ Chrome (كارت الكابشن والخلفية)
  video.py      ffmpeg: مشاهد، تجميع، صوت، تصدير
assets/fonts/   خط Cairo (SIL Open Font License)
examples/       مثال كامل
```

## الترخيص

MIT — الخط Cairo مرخّص بـ SIL OFL 1.1.
