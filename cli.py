#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SARD Video Pipeline CLI — the 4 stages from one command line.

  doctor    environment capability audit
  analyze   reference video -> shots + style analysis (+ optional VLM)
  scaffold  shots + narration lines -> script.json
  run       full pipeline: script.json -> final.mp4
  render    stage 2 only
  audio     stage 3 only
  assemble  stage 4 only
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline.common import SceneScript, ensure_dir, save_json  # noqa: E402


def _layout(script):
    t = 0.0
    for s in script.scenes:
        s.start = t
        t += s.duration


def cmd_doctor(args) -> int:
    from pipeline.doctor import audit, report
    import json
    print(report())
    print()
    print(json.dumps(audit(), indent=2))
    return 0


def cmd_analyze(args) -> int:
    from pipeline.stage1_style_script.scene_splitter import split_shots
    from pipeline.stage1_style_script.style_analyzer import analyze_reference
    from pipeline.common import save_json
    out = ensure_dir(args.out)
    shots = split_shots(args.video, threshold=args.threshold)
    save_json({"video": str(args.video), "shots": shots}, out / "shots.json")
    analysis = analyze_reference(args.video, out, shots=shots, vlm=args.vlm)
    print(f"shots: {len(shots)}")
    print(f"palette: {[c['hex'] for c in analysis.get('palette', [])[:5]]}")
    print(f"line_art: {analysis.get('line_art')}  "
          f"brightness: {analysis.get('brightness')}")
    if analysis.get("vlm"):
        v = analysis["vlm"]
        print("VLM:", v.get("description", v.get("error", ""))[:400])
    print(f"saved: {out}/shots.json, {out}/style_analysis.json")
    return 0


def cmd_scaffold(args) -> int:
    from pipeline.stage1_style_script.script_writer import (build_script,
                                                            load_narration_lines,
                                                            write_script)
    from pipeline.common import load_json
    shots = []
    if args.analysis:
        data = load_json(args.analysis)
        shots = [tuple(s) for s in data.get("shots", [])]
    if not shots:
        n = args.scenes
        shots = [(i * args.total / n, (i + 1) * args.total / n)
                 for i in range(n)]
    narrations = load_narration_lines(args.narrations) if args.narrations else None
    script = build_script(shots, narrations, title=args.title,
                          visual_type=args.visual_type, fps=args.fps,
                          resolution=(args.width, args.height),
                          style_profile=args.style_profile)
    print(write_script(script, args.output))
    return 0


def cmd_run(args) -> int:
    from pipeline.orchestrator import run_pipeline
    report = run_pipeline(args.script, args.out, backend=args.backend,
                          burn=args.burn, progress=print)
    print(f"FINAL: {report['final']}")
    return 0


def cmd_render(args) -> int:
    from pipeline.stage2_visual_gen.router import render_script
    script = SceneScript.load(args.script)
    _layout(script)
    meta = render_script(script, ensure_dir(args.workdir), backend=args.backend,
                         progress=print)
    save_json(meta, Path(args.workdir) / "render_meta.json")
    print(json.dumps(meta["frames"], indent=2))
    return 0


def cmd_audio(args) -> int:
    from pipeline.stage3_audio_captions.tts_engine import tts_for_script
    from pipeline.stage3_audio_captions.whisper_captions import (
        build_karaoke_ass, build_plain_srt)
    from pipeline.common import save_json
    script = SceneScript.load(args.script)
    _layout(script)
    work = ensure_dir(args.workdir)
    info = tts_for_script(script, work)
    payload = [{"scene_id": s.id, "audio": r["audio"], "engine": r["engine"],
                "duration": r["duration"], "words": r["words"]}
               for s, r in zip(script.scenes, info)]
    save_json(payload, work / "tts_info.json")
    per_scene = [{"scene": s, "words": r["words"]}
                 for s, r in zip(script.scenes, info)]
    build_karaoke_ass(script, per_scene, work / "captions.ass")
    build_plain_srt(script, per_scene, work / "captions.srt")
    print(f"audio + captions in {work}")
    return 0


def cmd_assemble(args) -> int:
    from pipeline.stage4_assembly.assembler import assemble
    from pipeline.common import load_json
    script = SceneScript.load(args.script)
    _layout(script)
    work = Path(args.workdir)
    meta = load_json(work / "render_meta.json")
    payload = load_json(work / "tts_info.json")
    by_id = {p["scene_id"]: p for p in payload}
    tts_for = [{"scene": s, "words": by_id.get(s.id, {}).get("words", []),
                "audio": by_id.get(s.id, {}).get("audio")}
               for s in script.scenes]
    ass = (work / "captions.ass") if args.burn else None
    out = assemble(script, meta["segments"], tts_for, work, args.output,
                   ass_path=ass, bgm=args.bgm)
    print(out)
    return 0


def _json_load(path):
    import json
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="sard_pipeline",
        description="4-stage style-mimic video pipeline (ابحث اكتشف ابتكر اعمل)")
    ap.add_argument("-v", "--verbose", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor").set_defaults(func=cmd_doctor)

    a = sub.add_parser("analyze")
    a.add_argument("video")
    a.add_argument("--out", default="analysis_out")
    a.add_argument("--threshold", type=float, default=27.0)
    a.add_argument("--vlm", action="store_true",
                   help="describe via Vision Model when SARD_VLM_API is set")
    a.set_defaults(func=cmd_analyze)

    s = sub.add_parser("scaffold")
    s.add_argument("--analysis", default=None,
                   help="shots.json from analyze (else synthetic grid)")
    s.add_argument("--output", default="script.json")
    s.add_argument("--narrations", default=None)
    s.add_argument("--title", default="")
    s.add_argument("--visual-type", default="2d_story")
    s.add_argument("--style-profile", default="be_kind")
    s.add_argument("--fps", type=int, default=24)
    s.add_argument("--width", type=int, default=720)
    s.add_argument("--height", type=int, default=1280)
    s.add_argument("--total", type=float, default=24.0)
    s.add_argument("--scenes", type=int, default=7)
    s.set_defaults(func=cmd_scaffold)

    r = sub.add_parser("run")
    r.add_argument("script")
    r.add_argument("--out", default="output_run")
    r.add_argument("--backend", default="auto")
    r.add_argument("--burn", action="store_true")
    r.set_defaults(func=cmd_run)

    rr = sub.add_parser("render")
    rr.add_argument("script")
    rr.add_argument("--workdir", default="work")
    rr.add_argument("--backend", default="auto")
    rr.set_defaults(func=cmd_render)

    au = sub.add_parser("audio")
    au.add_argument("script")
    au.add_argument("--workdir", default="work")
    au.set_defaults(func=cmd_audio)

    asm = sub.add_parser("assemble")
    asm.add_argument("script")
    asm.add_argument("--workdir", default="work")
    asm.add_argument("--output", default="final.mp4")
    asm.add_argument("--burn", action="store_true")
    asm.add_argument("--bgm", default="auto")
    asm.set_defaults(func=cmd_assemble)

    import json  # noqa: F401 (used in cmd_render)

    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="[%(levelname)s] %(message)s")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
