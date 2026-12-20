# SARD Video Pipeline — خط إنتاج الفيديو بأربع مراحل
### نظام توليد مقاطع تحاكي أي أسلوب مرجعي — ابحث / اكتشف / ابتكر / اعمل

> **الهدف**: أقوى محاكي ينسخ أسلوب أي مقطع تعطيه إياه ويولّد مقاطع متنوعة
> من ثلاث فئات: **أنيميشن قصصي 2D**، **شخصيات 2D داخل عوالم 3D**،
> **موشن جرافيك توضيحي** — بمشاهد JSON، تعليق صوتي، ترجمة كلمة-بكلمة،
> ومونتاج تلقائي إلى MP4.

---

## المعمارية / Architecture

```
┌─ Stage 1 ──────────────┐  ┌─ Stage 2 ─────────────────┐  ┌─ Stage 3 ──────────────┐  ┌─ Stage 4 ─────────┐
│ Style & Script Engine  │→ │ Visual Generation Layer   │→ │ Audio & Captions       │→ │ Auto-Assembly     │
│                        │  │                           │  │                        │  │                   │
│ PySceneDetect cuts     │  │ router by visual_type:    │  │ Edge-TTS (free)        │  │ FFmpeg concat     │
│ palette/lines/motion   │  │  2d_story: comfyui|svg    │  │ + WordBoundary events  │  │ narration aligned │
│ VLM hook (optional)    │  │  2d_in_3d: blender|cv2    │  │ = word-level timing    │  │ ducked BGM pad    │
│ → scenes JSON          │  │  motion: manim|svg_motion │  │ karaoke ASS burn       │  │ karaoke burn      │
│                        │  │ → frames → seg_*.mp4      │  │ procedural BGM         │  │ → final.mp4       │
└────────────────────────┘  └───────────────────────────┘  └────────────────────────┘  └───────────────────┘
```

## النتائج المجرّبة في هذه البيئة (بلا GPU)

| المكوّن | الحالة |
|---|---|
| PySceneDetect / ffmpeg cuts | ✅ يعمل |
| بصمة الأسلوب (k-means + Canny) | ✅ يعمل |
| 2D story محلي (SVG إجرائي — 7 مشاهد مقاسة من المرجع) | ✅ مجرّب 576 إطار 720×1280 |
| 2D في 3D محلي (OpenCV perspective + billboard) | ✅ يعمل |
| موشن جرافيك محلي (kinetic/chart/cards) | ✅ يعمل |
| Edge-TTS عربي + **WordBoundary** (توقيت كلمات بلا WhisperX!) | ✅ مجرّب |
| ترجمة كارaoke ASS محروقة (libass + HarfBuzz عربي) | ✅ مجرّب |
| BGM إجرائي + sidechain ducking | ✅ مجرّب |
| ComfyUI/AnimateDiff/IP-Adapter | 🔌 محول كامل — يحتاج GPU host (COMFYUI_URL) |
| Blender bpy | 🔌 مولد كود كامل — يحتاج blender binary |
| Manim | 🔌 مولد كود كامل — يحتاج manim |
| WhisperX | ⏳ اختياري للصوت الخارجي |

## البدء السريع / Quick start

```bash
bash setup.sh                            # deps + Arabic fonts + audit
python cli.py doctor                     # تقرير قدرات البيئة JSON

# توليد الفيديو الكامل من سيناريو JSON (المراحل الأربع):
python cli.py run examples/be_kind_for_no_reason/script.json \
    --out output/be_kind --burn

# تحليل أي مقطع مرجعي → لقطات + بصمة أسلوب (+ VLM اختياري):
python cli.py analyze REFERENCE.mp4 --out analysis_out --vlm

# بناء سيناريو جديد من التحليل + سطور التعليق:
python cli.py scaffold --analysis analysis_out/shots.json \
    --narrations lines.txt --title "My Video" --output script.json
```

## عقد البيانات / Data contract (script.json)

```json
{
  "meta": {"title": "...", "resolution": [720, 1280], "fps": 24,
           "style_profile": "be_kind", "narration_engine": "edge",
           "captions_style": "karaoke", "bgm": "auto"},
  "scenes": [{
    "id": "s1", "duration": 4.0, "visual_type": "2d_story",
    "assets": ["be_kind/s1"], "motion": "walk_cycle",
    "camera": {"move": "push_in", "strength": 0.05},
    "narration": "…", "voice": "ar-SA-HamedNeural",
    "transition": "fade", "extras": {}
  }]
}
```

- `be_kind/s1..s7` = القوالب المجرّبة (مقاسة من ورقة المرجع — راجع
  `reference/style_notes.md`)
- `visual_type` يوجّه السلسلة: `2d_story` / `2d_in_3d` / `motion_graphics`
- `extras` للـ motion graphics: `{"mg_type": "chart", "chart": {...}}` إلخ

## اختبار سريع

```bash
python tests/test_pipeline.py   # 8 اختبارات، ALL PASS بلا شبكة/GPU
```

## الوثائق

- `docs/ARCHITECTURE.md` — تفصيل المراحل وعقود البيانات
- `docs/GPU_SETUP.md` — تشغيل ComfyUI/AnimateDiff/IP-Adapter/Blender/Manim
- `reference/style_notes.md` — ثوابت أسلوب المرجع المقاسة

## الإطار / Framework mapping (كما في المخطط)
| المخطط | التنفيذ |
|---|---|
| ComfyUI + AnimateDiff/CogVideoX/Wan2.1 + IP-Adapter | `chain_2d_story/comfyui_client.py` + `config/workflows/` |
| Blender Python API + OpenCV | `chain_2d_in_3d/blender_scene.py` + `opencv_pseudo3d.py` |
| Manim / Remotion | `chain_motion_graphics/manim_generator.py` + `svg_motion.py` |
| Kokoro-82M / Edge-TTS | `stage3_audio_captions/tts_engine.py` |
| WhisperX word timestamps | `stage3_audio_captions/whisper_captions.py` (اختياري؛ الافتراضي WordBoundary) |
| MoviePy / FFmpeg | `stage4_assembly/assembler.py` (FFmpeg) |

## License
MIT — انظر [LICENSE](LICENSE).
