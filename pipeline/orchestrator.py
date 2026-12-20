# -*- coding: utf-8 -*-
"""Pipeline orchestrator — runs the 4 stages end-to-end on script.json:

    script.json ─► stage2 (visual router) ─► segments
                ─► stage3 (TTS + word captions + BGM)
                ─► stage4 (assembly)     ─► final.mp4 (+ report.json)
"""
from __future__ import annotations

from pathlib import Path

from pipeline.common import LOG, SceneScript, ensure_dir, save_json


def run_pipeline(script_path, out_dir, backend: str = "auto", burn: bool = False,
                 progress=None) -> dict:
    out_dir = ensure_dir(out_dir)
    script = SceneScript.load(script_path)
    problems = script.validate()
    if problems:
        raise ValueError(f"script problems: {problems}")
    script.layout_timing()
    LOG.info("== pipeline: '%s' | %d scenes | %.1fs | backend=%s",
             script.title, len(script.scenes), script.duration, backend)

    # ---- stage 2: visual generation
    from pipeline.stage2_visual_gen.router import render_script
    if progress:
        progress("stage 2: visual generation")
    meta = render_script(script, out_dir, backend=backend, progress=progress)

    # ---- stage 3: narration + captions + bgm source
    from pipeline.stage3_audio_captions.tts_engine import tts_for_script
    from pipeline.stage3_audio_captions.whisper_captions import (
        build_karaoke_ass, build_plain_srt)
    if progress:
        progress("stage 3: narration + captions")
    info = tts_for_script(script, out_dir)
    payload = [{"scene_id": s.id, "audio": r["audio"], "engine": r["engine"],
                "duration": r["duration"],
                "words": [{"w": w["w"], "start": w["start"], "end": w["end"]}
                          for w in r["words"]]}
               for s, r in zip(script.scenes, info)]
    save_json(payload, out_dir / "tts_info.json")
    per_scene = [{"scene": s, "words": r["words"]}
                 for s, r in zip(script.scenes, info)]
    ass_path = None
    if script.captions_style != "none" and any(p["words"] for p in payload):
        ass_path = build_karaoke_ass(script, per_scene, out_dir / "captions.ass")
        build_plain_srt(script, per_scene, out_dir / "captions.srt")

    # ---- stage 4: assembly
    from pipeline.stage4_assembly.assembler import assemble
    if progress:
        progress("stage 4: assembly")
    tts_for = [{"scene": s, "words": r["words"], "audio": r["audio"]}
               for s, r in zip(script.scenes, info)]
    out_mp4 = out_dir / f"{script.title or 'final'}.mp4".replace(" ", "_")
    final = assemble(script, meta["segments"], tts_for, out_dir, out_mp4,
                     ass_path=ass_path if (burn and ass_path) else None,
                     bgm=script.bgm)

    report = {
        "script": str(script_path), "title": script.title,
        "resolution": script.resolution, "fps": script.fps,
        "duration": script.duration,
        "segments": meta["segments"],
        "backends": {k: v["backend"] for k, v in meta["frames"].items()},
        "tts_engines": payload and [p["engine"] for p in payload],
        "captions_ass": ass_path, "burned": bool(burn and ass_path),
        "final": final,
    }
    save_json(report, out_dir / "run_report.json")
    LOG.info("== done: %s", final)
    return report
