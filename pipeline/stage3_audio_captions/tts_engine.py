# -*- coding: utf-8 -*-
"""Stage 3a — narration TTS with word-level timestamps.

Primary: Edge-TTS (free, no API key) with `boundary="WordBoundary"` —
streams per-word start/end at millisecond precision, which powers the
karaoke captions WITHOUT WhisperX.

Fallbacks: kokoro (local, needs torch) -> silent track with evenly
distributed word timing (pipeline never hard-fails).
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from pipeline.common import LOG, Scene, SceneScript, ensure_dir, probe_duration


def _evenly_timed(text: str, duration: float) -> list:
    toks = [t for t in text.split() if t] or ["…"]
    n = max(len(toks), 1)
    return [{"w": t, "start": round(duration * i / n, 2),
             "end": round(duration * (i + 1) / n, 2)}
            for i, t in enumerate(toks)]


async def _edge_stream(text: str, voice: str, out_mp3: Path) -> list:
    import edge_tts
    com = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    words, audio = [], bytearray()
    async for chunk in com.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            words.append({"w": chunk["text"],
                          "start": round(chunk["offset"] / 1e7, 2),
                          "end": round((chunk["offset"] + chunk["duration"]) / 1e7, 2)})
    out_mp3.write_bytes(bytes(audio))
    return words


def _edge(scene: Scene, out_mp3: Path) -> tuple:
    words = asyncio.run(_edge_stream(scene.narration, scene.voice, out_mp3))
    dur = probe_duration(out_mp3)
    if not words:
        words = _evenly_timed(scene.narration, dur)
    return words, dur


def _kokoro(scene: Scene, out_wav: Path) -> tuple:
    try:
        from kokoro import KPipeline
        import numpy as np
        import soundfile as sf
    except ImportError as e:
        raise RuntimeError("kokoro requires: pip install kokoro soundfile "
                           "(+ espeak-ng)") from e
    pipe = KPipeline(lang_code="a" if scene.voice.startswith("ar") else "b")
    chunks = []
    for _, _, audio in pipe(scene.narration, voice="af_heart"):
        chunks.append(np.asarray(audio))
    if not chunks:
        raise RuntimeError("kokoro produced no audio")
    wav = np.concatenate(chunks)
    sf.write(str(out_wav), wav, 24000, subtype="PCM_16")
    dur = len(wav) / 24000.0
    return _evenly_timed(scene.narration, dur), dur


def _silent(scene: Scene, out_wav: Path) -> tuple:
    from pipeline.common import run
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{scene.duration:.2f}",
         str(out_wav)])
    return _evenly_timed(scene.narration, scene.duration), scene.duration


def synthesize_scene(scene: Scene, workdir, engine: str = "edge") -> dict:
    if not scene.narration.strip():
        return {"audio": None, "words": [], "engine": "none", "duration": 0.0}
    out_dir = ensure_dir(Path(workdir) / "audio")
    result = None
    if engine == "edge":
        try:
            mp3 = out_dir / f"vo_{scene.id}.mp3"
            words, dur = _edge(scene, mp3)
            result = {"audio": str(mp3), "words": words, "engine": "edge",
                      "duration": dur}
        except Exception as e:  # noqa: BLE001
            LOG.warning("edge-tts failed (%s) -> silent", e)
    elif engine == "kokoro":
        try:
            wav = out_dir / f"vo_{scene.id}.wav"
            words, dur = _kokoro(scene, wav)
            result = {"audio": str(wav), "words": words, "engine": "kokoro",
                      "duration": dur}
        except Exception as e:  # noqa: BLE001
            LOG.warning("kokoro failed (%s) -> silent", e)
    if result is None:
        wav = out_dir / f"vo_{scene.id}.wav"
        words, dur = _silent(scene, wav)
        result = {"audio": str(wav), "words": words, "engine": "silent",
                  "duration": dur}
    LOG.info("[stage3] %s: engine=%s words=%d (%.1fs)", scene.id,
             result["engine"], len(result["words"]), result["duration"])
    return result


def tts_for_script(script: SceneScript, workdir) -> list:
    engine = script.narration_engine or "edge"
    return [synthesize_scene(s, workdir, engine=engine) for s in script.scenes]
