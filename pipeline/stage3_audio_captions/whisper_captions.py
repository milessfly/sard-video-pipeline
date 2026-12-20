# -*- coding: utf-8 -*-
r"""Stage 3b — captions from word-level timestamps.

  * plain SRT (grouped cues)
  * karaoke ASS (\k per word, centisecond) for burn-in via libass

Timing sources (best first):
  1. Edge-TTS WordBoundary (from tts_engine.py) — millisecond exact
  2. WhisperX forced alignment (optional import; for user-provided audio)
  3. Forced script timing (even distribution)

Also: WhisperX alignment helper for external voiceover files.
"""
from __future__ import annotations

from pathlib import Path

from pipeline.common import LOG, ensure_dir


def _ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def group_cues(words: list, max_words=4, max_dur=2.6) -> list:
    """[(start, end, [(ws, we, text), ...])] from [{'w','start','end'}]."""
    cues, cur = [], []
    for w in words:
        ws, we = float(w["start"]), float(w.get("end", w["start"] + 0.3))
        if cur and (len(cur) >= max_words or ws - cur[-1][1] > 0.7
                    or we - cur[0][0] > max_dur):
            cues.append((cur[0][0], cur[-1][1], cur))
            cur = []
        cur.append((ws, we, w["w"]))
    if cur:
        cues.append((cur[0][0], cur[-1][1], cur))
    return cues


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{size},&H00FFFFFF,&H002AC8F2,&H00141014,&H00000000,-1,0,0,0,100,100,0,0,1,5,2,2,50,50,{marginv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def build_karaoke_ass(script, tts_info: list, out_path) -> str:
    """tts_info: [{'scene': Scene, 'words': [...]}] — scene-local seconds."""
    W, H = script.resolution
    header = ASS_HEADER.format(width=W, height=H,
                               font="Noto Naskh Arabic, DejaVu Sans",
                               size=52, marginv=max(110, int(H * 0.09)))
    events = []
    for item in tts_info:
        if not item or not item.get("words"):
            continue
        scene = item["scene"]
        offset = float(scene.start) if getattr(scene, "start", None) else 0.0
        for (cs, ce, words) in group_cues(item["words"]):
            parts = []
            prev = cs
            for (ws, we, text) in words:
                k = int(round((max(0.0, ws - prev) + (we - ws)) * 100))
                parts.append(f"{{\\k{k}}}{text} ")
                prev = we
            end = ce + 0.35
            events.append(f"Dialogue: 0,{_ass_time(offset + cs)},"
                          f"{_ass_time(offset + end)},Cap,,0,0,0,,"
                          f"{''.join(parts).strip()}\n")
    out_path = Path(out_path)
    ensure_dir(out_path.parent)
    out_path.write_text(header + "".join(events), encoding="utf-8")
    LOG.info("[captions] karaoke ASS: %s (%d events)", out_path, len(events))
    return str(out_path)


def build_plain_srt(script, tts_info: list, out_path) -> str:
    blocks, idx = [], 0
    for item in tts_info:
        if not item or not item.get("words"):
            continue
        scene = item["scene"]
        offset = float(scene.start) if getattr(scene, "start", None) else 0.0
        for (cs, ce, words) in group_cues(item["words"], max_words=5,
                                          max_dur=3.2):
            idx += 1
            text = " ".join(w[2] for w in words)
            blocks.append(f"{idx}\n{_srt_time(offset + cs)} --> "
                          f"{_srt_time(offset + max(ce, cs + 0.5))}\n{text}\n")
    out_path = Path(out_path)
    ensure_dir(out_path.parent)
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    LOG.info("[captions] plain SRT: %s (%d blocks)", out_path, len(blocks))
    return str(out_path)


def libass_available() -> bool:
    import subprocess
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                           capture_output=True, text=True, timeout=15)
        return " ass " in p.stdout
    except Exception:
        return False


def burn_captions(video_in, ass_path, video_out, crf=18) -> str:
    if not libass_available():
        raise RuntimeError("ffmpeg libass missing — ship .ass/.srt side files")
    sub = str(ass_path).replace("\\", "/").replace(":", "\\:")
    from pipeline.common import run
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video_in), "-vf",
         f"ass='{sub}'", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "copy",
         str(video_out)])
    LOG.info("[captions] burned into %s", video_out)
    return str(video_out)


def align_whisperx(audio_path: str, transcript: str, language: str = "ar") -> list:
    """Optional WhisperX alignment (needs: pip install whisperx torch)."""
    try:
        import torch
        import whisperx
    except ImportError as e:
        raise RuntimeError("whisperx requires: pip install whisperx torch — "
                           "the default path uses Edge-TTS WordBoundary "
                           "timing instead") from e
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = whisperx.load_model("small", device, compute_type="int8")
    audio = whisperx.load_audio(str(audio_path))
    result = model.transcribe(str(audio), language=language)
    align_model, meta = whisperx.load_align_model(language_code=language,
                                                  device=device)
    aligned = whisperx.align(result["segments"], align_model, meta,
                             str(audio), device, return_char_alignments=False)
    words = []
    for seg in aligned.get("segments", []):
        for w in seg.get("words", []):
            if w.get("word"):
                words.append({"w": w["word"].strip(),
                              "start": round(float(w["start"]), 2),
                              "end": round(float(w["end"]), 2)})
    LOG.info("[align] whisperx: %d words", len(words))
    return words
