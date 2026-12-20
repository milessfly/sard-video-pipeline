# Architecture — تفصيل المراحل الأربع

## تدفق البيانات

```
REFERENCE VIDEO ─Stage1─► shots.json + style_analysis.json ─scaffold─► script.json
script.json ─Stage2─► work/frames_<scene>/f_*.png ─encode─► work/seg_<scene>.mp4
script.json ─Stage3─► work/audio/vo_<scene>.mp3 + words ─build─► captions.ass/.srt
segments+audio ─Stage4─► video_full.mp4 → [burn] → ducked mix → final.mp4
```

## Stage 1 — Style & Script Engine
- `scene_splitter.py`: PySceneDetect ContentDetector؛ fallback = ffmpeg scene scores
- `style_analyzer.py`: fingerprint محلي دائماً (palette k-means، Canny edge
  density، brightness) + `vlm_describe()` اختياري لأي OpenAI-compatible API
  (SARD_VLM_API) — يصف الألوان والأسلوب وزوايا الكاميرا وحركة النصوص
- `script_writer.py`: لقطة = مشهد؛ التعليق من ملف lines؛ كاميرا موصى بها

## Stage 2 — Visual Generation Layer
واجهة كل خلفية موحدة: `render_scene(scene, workdir) -> (frames_dir, n)`
ثم `encode_frames()` يرمّز كل مشهد على حدة (chunked OOM-safe).

### chain_2d_story
- `procedural_2d.py` (محلي دائماً): canvas أسود + عنوان مائل كريمي y=443 +
  لوحة y=490 (720×450) + camera transform (push/pull/pan/orbit/rotate/static
  حول مركز اللوحة) + قوالب الحزمة `be_kind/s1..s7` أو تركيبة عامة
- `comfyui_client.py`: POST /prompt → poll /history → GET /view؛ حقن
  `__PROMPT__/__FRAMES__/__FPS__/__WIDTH__/__HEIGHT__/__SEED__` في
  `config/workflows/animatediff_ipadapter.json` (AnimateDiff + IPAdapterAdvanced
  بمرجع شخصية input/character_ref.png = ثبات الشخصية؛ VHS_VideoCombine)

### chain_2d_in_3d
- `opencv_pseudo3d.py` (محلي): سماء متدرجة SVG→PNG + sun glow (addWeighted)،
  سكاي لاين ×2 parallax بنوافذ مضاءة، شبكة أرضية منظورية تتقارب للـ vanishing
  point، شخصية billboard (PNG شفاف من المكتبة) + dolly scale + bob + ظل،
  vignette
- `blender_scene.py`: يولّد سكربت bpy (أرض، سماء، مدينة seeded، شمس، كاميرا
  keyframes حسب move، billboard شفاف TRACK_TO) ويشغّله headless؛ إن لم يوجد
  blender يُصدَّر السكربت فقط ويُسقط الموجّه لـ pseudo3d

### chain_motion_graphics
- `svg_motion.py` (محلي): kinetic typography (كلمة-كلمة + خط سفلي)، bar chart
  (نمو + عدّاد قيم)، cards (انزلاق + check)، counter — كلها من extras
- `manim_generator.py`: يولّد كود Manim CE بنفس المفردات ويشغّل `manim -ql`

## Stage 3 — Audio & Captions
- `tts_engine.py`: edge-tts `boundary="WordBoundary"` → mp3 + words[{w,start,end}]
  (10ms) — **بديل WhisperX المدمج**؛ fallbacks: kokoro → silent موزّع
- `whisper_captions.py`: SRT عادي + ASS كارaoke (\k centiseconds) +
  `burn_captions()` عبر فلتر `ass` (libass) + `align_whisperx()` اختياري
- `audio_mixer.py`: pad وتري إجرائي بmoods + vo_track (apad/atrim لكل مشهد) +
  sidechain ducking

## Stage 4 — assembler.py
concat → burn اختياري → duck mix → mux H.264+AAC faststart.

## عقود إضافية
- `tts_info.json`: `[{"scene_id","audio","engine","duration","words":[…]}]`
- `run_report.json`: تقرير التشغيل الكامل (segments, backends, engines, final)

## مقاييس الأداء المجرّبة (2CPU/4GB)
- procedural_2d: ~107ms/إطار 720×1280 → مشهد 4s ≈ 12s رسم + 3s ترميز
- التجميع الكامل 24s (576 إطار) ≈ 2-3 دقائق شاملة الحرق
