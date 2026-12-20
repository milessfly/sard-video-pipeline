# -*- coding: utf-8 -*-
"""Pipeline self-tests (no network, no GPU required):
python tests/test_pipeline.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

TMP = Path("/tmp/sard_pipeline_tests")
RESULTS = []


def check(name, fn):
    try:
        fn()
        RESULTS.append((name, True, ""))
        print(f"PASS {name}")
    except Exception as e:  # noqa: BLE001
        RESULTS.append((name, False, f"{type(e).__name__}: {e}"))
        print(f"FAIL {name}: {type(e).__name__}: {e}")


def _synth_video(path, dur=3.0):
    from pipeline.common import run
    inputs, filters = [], []
    for i, col in enumerate(("red", "blue", "green")):
        inputs += ["-f", "lavfi", "-i", f"color=c={col}:s=160x284:d=1"]
    for i in range(3):
        filters.append(f"[{i}:v]scale=160:284,setsar=1[v{i}]")
    fc = (";".join(filters) + ";"
          + "".join(f"[v{i}]" for i in range(3)) + "concat=n=3:v=1:a=0[out]")
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc,
         "-map", "[out]", "-t", str(dur), "-c:v", "libx264", "-preset",
         "ultrafast", "-pix_fmt", "yuv420p", str(path)])


def t_script_model():
    from pipeline.common import SceneScript
    p = Path(__file__).parent.parent / "examples" / "be_kind_for_no_reason" / "script.json"
    script = SceneScript.load(p)
    assert len(script.scenes) == 7
    assert abs(script.duration - 24.0) < 0.01
    assert script.scenes[2].template == "be_kind/s3"
    script.layout_timing()
    assert abs(script.scenes[3].start - 12.0) < 0.01
    out = TMP / "roundtrip.json"
    script.save(out)
    again = SceneScript.load(out)
    assert again.scenes[1].narration == script.scenes[1].narration
    assert script.validate() == []


def t_shot_splitter():
    from pipeline.stage1_style_script.scene_splitter import split_shots
    v = TMP / "synth.mp4"
    _synth_video(v)
    shots = split_shots(v)
    assert len(shots) >= 2, f"got {shots}"


def t_style_fingerprint():
    from pipeline.stage1_style_script.scene_splitter import split_shots
    from pipeline.stage1_style_script.style_analyzer import analyze_reference
    v = TMP / "synth.mp4"
    analysis = analyze_reference(v, TMP, vlm=False)
    assert analysis.get("palette"), "palette empty"
    assert "brightness" in analysis


def t_procedural_2d():
    from pipeline.common import SceneScript
    from pipeline.stage2_visual_gen.chain_2d_story.procedural_2d import \
        Procedural2DBackend
    p = Path(__file__).parent.parent / "examples" / "be_kind_for_no_reason" / "script.json"
    script = SceneScript.load(p)
    script.scenes[0].duration = 1.0   # fast test
    be = Procedural2DBackend(script)
    frames_dir, n = be.render_scene(script.scenes[0], TMP)
    files = sorted(Path(frames_dir).glob("f_*.png"))
    assert len(files) == 24
    assert files[0].stat().st_size > 8000


def t_mg_svg():
    from pipeline.common import Scene, SceneScript
    from pipeline.stage2_visual_gen.chain_motion_graphics.svg_motion import \
        MotionGraphicsBackend
    script = SceneScript(title="mg", fps=12, resolution=[360, 640])
    s1 = Scene(id="k", duration=1.0, visual_type="motion_graphics",
               extras={"mg_type": "kinetic", "title": "محرك سارد",
                       "subtitle": "تجربة"})
    s2 = Scene(id="c", duration=1.0, visual_type="motion_graphics",
               extras={"mg_type": "chart", "title": "نمو",
                       "chart": {"labels": ["أ", "ب"], "values": [0.4, 0.9],
                                 "unit": "%"}})
    be = MotionGraphicsBackend(script)
    d1, n1 = be.render_scene(s1, TMP)
    d2, n2 = be.render_scene(s2, TMP)
    assert n1 == 12 and n2 == 12


def t_pseudo3d():
    from pipeline.common import Scene, SceneScript
    from pipeline.stage2_visual_gen.chain_2d_in_3d.opencv_pseudo3d import \
        Pseudo3DBackend
    script = SceneScript(title="p3", fps=10, resolution=[270, 480])
    s = Scene(id="w", duration=0.8, visual_type="2d_in_3d",
              assets=["lady"], camera={"move": "push_in"})
    be = Pseudo3DBackend(script)
    d, n = be.render_scene(s, TMP)
    import cv2
    img = cv2.imread(str(Path(d) / "f_0004.png"))
    assert img is not None and img.shape == (480, 270, 3)


def t_captions():
    from pipeline.common import Scene, SceneScript
    from pipeline.stage3_audio_captions.whisper_captions import (
        build_karaoke_ass, build_plain_srt)
    script = SceneScript(title="t", scenes=[Scene(id="s1", duration=2.0)])
    script.layout_timing()
    words = [{"w": "مرحبا", "start": 0.1, "end": 0.6},
             {"w": "بالعالم", "start": 0.7, "end": 1.4}]
    info = [{"scene": script.scenes[0], "words": words}]
    a = build_karaoke_ass(script, info, TMP / "cap.ass")
    s = build_plain_srt(script, info, TMP / "cap.srt")
    ta = Path(a).read_text(encoding="utf-8")
    assert "\\k" in ta and "Dialogue" in ta and "مرحبا" in ta
    ts = Path(s).read_text(encoding="utf-8")
    assert "-->" in ts


def t_assembler():
    from pipeline.common import Scene, SceneScript, run
    from pipeline.stage4_assembly.assembler import assemble
    script = SceneScript(title="asm", fps=24, resolution=[160, 284],
                         bgm="off",
                         scenes=[Scene(id="s1", duration=1.0),
                                 Scene(id="s2", duration=1.0)])
    script.layout_timing()
    work = TMP / "asm"
    work.mkdir(parents=True, exist_ok=True)
    segs = []
    for i, col in enumerate(("red", "blue")):
        seg = work / f"seg_s{i+1}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", f"color=c={col}:s=160x284:d=1", "-c:v", "libx264",
             "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(seg)])
        segs.append(str(seg))
    tts = [{"scene": script.scenes[0], "words": [], "audio": None},
           {"scene": script.scenes[1], "words": [], "audio": None}]
    final = assemble(script, segs, tts, work, work / "final.mp4", bgm="off")
    from pipeline.common import probe_duration
    assert abs(probe_duration(final) - 2.0) < 0.3, probe_duration(final)


if __name__ == "__main__":
    TMP.mkdir(parents=True, exist_ok=True)
    check("script_model", t_script_model)
    check("shot_splitter", t_shot_splitter)
    check("style_fingerprint", t_style_fingerprint)
    check("procedural_2d", t_procedural_2d)
    check("mg_svg", t_mg_svg)
    check("pseudo3d", t_pseudo3d)
    check("captions", t_captions)
    check("assembler", t_assembler)
    fails = [r for r in RESULTS if not r[1]]
    print(f"\n{'ALL PASS' if not fails else 'FAILURES: ' + str(fails)}")
    sys.exit(1 if fails else 0)
