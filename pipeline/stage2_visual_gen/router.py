# -*- coding: utf-8 -*-
"""Stage 2 router — picks the best available backend per scene.

Availability ladder (auto):
  2d_story        -> comfyui (COMFYUI_URL reachable) else procedural_2d
  2d_in_3d        -> blender (binary found) else opencv_pseudo3d
  motion_graphics -> manim (importable) else svg_motion
"""
from __future__ import annotations

import shutil
from pathlib import Path

from pipeline.common import LOG, SceneScript, encode_frames


def availability() -> dict:
    caps = {"procedural_2d": True, "pseudo3d": True, "mg_svg": True}
    caps["comfyui"] = _comfyui_ok()
    caps["blender"] = bool(os.environ.get("BLENDER_BIN") or shutil.which("blender"))
    caps["manim"] = _importable("manim")
    return caps


def _importable(mod):
    import importlib.util
    try:
        return importlib.util.find_spec(mod) is not None
    except Exception:
        return False


def _comfyui_ok() -> bool:
    url = os.environ.get("COMFYUI_URL")
    if not url:
        return False
    import urllib.request
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/system_stats",
                                    timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


import os  # noqa: E402


def choose_backend(scene, forced: str | None, caps: dict) -> str:
    if forced and forced != "auto":
        return forced
    ladder = {"2d_story": ("comfyui", "procedural_2d"),
              "2d_in_3d": ("blender", "pseudo3d"),
              "motion_graphics": ("manim", "mg_svg")}
    prefs = ladder.get(scene.visual_type, ("procedural_2d",))
    for name in prefs:
        if caps.get(name):
            return name
    return prefs[-1]


def render_script(script: SceneScript, workdir, backend: str = None,
                  progress=None) -> dict:
    """Render all scenes -> segments.  Returns metadata dict."""
    workdir = Path(workdir)
    caps = availability()
    segs, frames_info = [], {}
    for i, scene in enumerate(script.scenes):
        be = choose_backend(scene, backend, caps)
        LOG.info("[stage2] scene %s (%s) -> backend=%s", scene.id,
                 scene.visual_type, be)
        frames_dir = None
        n = 0
        seg = workdir / f"seg_{scene.id}.mp4"
        produced_directly = False
        if be == "procedural_2d":
            from pipeline.stage2_visual_gen.chain_2d_story.procedural_2d import \
                Procedural2DBackend
            be_obj = Procedural2DBackend(script)
            frames_dir, n = be_obj.render_scene(scene, workdir, progress)
        elif be == "comfyui":
            from pipeline.stage2_visual_gen.chain_2d_story.comfyui_client import \
                ComfyUIBackend
            be_obj = ComfyUIBackend(script)
            frames_dir, n = be_obj.render_scene(scene, workdir)
        elif be == "pseudo3d":
            from pipeline.stage2_visual_gen.chain_2d_in_3d.opencv_pseudo3d import \
                Pseudo3DBackend
            be_obj = Pseudo3DBackend(script)
            frames_dir, n = be_obj.render_scene(scene, workdir, progress)
        elif be == "blender":
            from pipeline.stage2_visual_gen.chain_2d_in_3d.blender_scene import \
                BlenderBackend
            be_obj = BlenderBackend(script)
            frames_dir, n = be_obj.render_scene(scene, workdir, progress)
            if not frames_dir:
                # blender missing -> script exported only, fall back
                LOG.warning("[router] blender unavailable — pseudo3d fallback")
                from pipeline.stage2_visual_gen.chain_2d_in_3d.opencv_pseudo3d import \
                    Pseudo3DBackend as P3
                be = "pseudo3d"
                frames_dir, n = P3(script).render_scene(scene, workdir,
                                                        progress)
        elif be == "manim":
            from pipeline.stage2_visual_gen.chain_motion_graphics.manim_generator import \
                ManimBackend
            try:
                be_obj = ManimBackend(script)
                frames_dir, n = be_obj.render_scene(scene, workdir, progress)
            except Exception as e:  # noqa: BLE001
                LOG.warning("[router] manim failed (%s) — svg_motion fallback", e)
                be = "mg_svg"
        elif be == "mg_svg":
            from pipeline.stage2_visual_gen.chain_motion_graphics.svg_motion import \
                MotionGraphicsBackend
            be_obj = MotionGraphicsBackend(script)
            frames_dir, n = be_obj.render_scene(scene, workdir, progress)
        else:
            raise RuntimeError(f"unknown backend {be}")

        if be == "manim":
            # manim backend already produced frames; encode without fades
            encode_frames(frames_dir, script.fps, seg, count=n)
        else:
            fade = 0.35 if scene.transition == "fade" else 0.0
            encode_frames(frames_dir, script.fps, seg, count=n,
                          fade_in=fade, fade_out=0.3)
        segs.append(str(seg))
        frames_info[scene.id] = {"backend": be, "frames_dir": str(frames_dir),
                                 "frames": n}
        if progress:
            progress(f"scene {scene.id} done ({be}, {n} frames)")
    return {"segments": segs, "frames": frames_info, "caps": caps}
