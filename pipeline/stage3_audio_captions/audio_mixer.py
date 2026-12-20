# -*- coding: utf-8 -*-
"""Stage 3c — audio: procedural BGM pad + narration track + sidechain ducking.

generate_pad() synthesizes a soft chord bed (numpy, no assets) by mood;
build_vo_track() places each scene's narration at its scene start;
duck_and_mix() uses ffmpeg sidechaincompress so the music dips under the
voice — exactly the 'sync voiceover with background music' blueprint step.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from pipeline.common import LOG, SceneScript, ensure_dir, run

CHORDS = {
    "warm":  [174.61, 220.00, 261.63, 329.63],   # Fmaj7
    "calm":  [130.81, 196.00, 261.63, 329.63],   # Cmaj low
    "bright":[261.63, 329.63, 392.00, 493.88],   # Cmaj high
    "sad":   [220.00, 261.63, 329.63, 392.00],   # Am-ish
}


def generate_pad(out_wav, duration: float, mood: str = "warm",
                 sr: int = 44100, gain: float = 0.35) -> str:
    out_wav = str(out_wav)
    ensure_dir(Path(out_wav).parent)
    t = np.arange(int(duration * sr)) / sr
    voices = []
    for i, freq in enumerate(CHORDS.get(mood, CHORDS["warm"])):
        det = freq * (1 + 0.0016)
        lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.06 * t + i * 1.3)
        voices.append((np.sin(2 * np.pi * freq * t)
                       + 0.5 * np.sin(2 * np.pi * det * t)) * 0.22 * lfo)
    sig = np.sum(voices, axis=0)
    fi, fo = int(1.5 * sr), int(2.5 * sr)
    if len(sig) > fi + fo:
        sig[:fi] *= np.linspace(0, 1, fi)
        sig[-fo:] *= np.linspace(1, 0, fo)
    peak = float(np.max(np.abs(sig))) or 1.0
    sig = (sig / peak * min(gain, 1.0) * 32767 * 0.9).astype(np.int16)
    import soundfile as sf
    sf.write(out_wav, sig, sr, subtype="PCM_16")
    LOG.info("[bgm] pad: %s (%.1fs, %s)", out_wav, duration, mood)
    return out_wav


def build_vo_track(script: SceneScript, tts_info: list, out_wav) -> str:
    work = ensure_dir(Path(out_wav).parent / "vo_parts")
    parts = []
    for i, (scene, info) in enumerate(zip(script.scenes, tts_info)):
        part = work / f"vo_{i:02d}.wav"
        dur = scene.duration
        audio = info.get("audio") if info else None
        if audio:
            run(["ffmpeg", "-y", "-v", "error", "-i", str(audio),
                 "-af", f"apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}",
                 "-ar", "44100", "-ac", "2", str(part)])
        else:
            run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                 "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{dur:.3f}",
                 str(part)])
        parts.append(str(part))
    lst = work / "concat.txt"
    with open(lst, "w") as fh:
        for p in parts:
            fh.write(f"file '{Path(p).resolve()}'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), str(out_wav)])
    return str(out_wav)


def duck_and_mix(vo_wav, bgm_wav, out_wav, gain: float = 0.22) -> str:
    run(["ffmpeg", "-y", "-v", "error",
         "-i", str(vo_wav), "-i", str(bgm_wav), "-filter_complex",
         f"[1:a]volume={gain}[bg];"
         "[bg][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=180:"
         "release=650:makeup=1[duck];"
         "[0:a][duck]amix=inputs=2:duration=first:dropout_transition=2[a]",
         "-map", "[a]", "-ar", "44100", "-ac", "2", str(out_wav)])
    LOG.info("[bgm] ducked mix: %s", out_wav)
    return str(out_wav)
