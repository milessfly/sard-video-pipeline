# -*- coding: utf-8 -*-
"""Procedural 2D backend — the proven vector pipeline, data-driven.

Renders script.json scenes at 720x1280@fps:
  black canvas + italic cream title (y=443) + framed panel (y=490, 720x450)
  + camera transform (push_in / pull_out / pan / orbit / rotate / static)
  + scene composition from the style pack (scenes_pack.py — the 7 proven
  'Be kind for no reason' compositions measured against sheet A).

Template tokens:  assets[0] = "<pack>/sN" (e.g. "be_kind/s3").
Scenes without a pack template get a generic warm composition driven by
motion + palette.
"""
from __future__ import annotations

from pathlib import Path

import cairosvg

from pipeline.common import (LOG, Scene, SceneScript, clamp, ease, ensure_dir,
                             has_arabic, run, shape_ar, xml_escape)
from . import scenes_pack as pack
from .library import f, g  # proven svg helpers

PANEL_Y = 490
PANEL_H = 450


class Procedural2DBackend:
    name = "procedural_2d"

    def __init__(self, script: SceneScript):
        self.script = script
        self.W, self.H = script.resolution

    # ------------------------------------------------------------ pack map
    def _pack_fn(self, template: str):
        """'be_kind/s3' -> (fn, native_duration) or None."""
        if not template or "/" not in template:
            return None
        pack_name, idx = template.split("/", 1)
        if pack_name != "be_kind" or not idx.startswith("s"):
            return None
        try:
            i = int(idx[1:]) - 1
            return pack.SCENES[i]
        except (IndexError, ValueError):
            return None

    # ------------------------------------------------------------ frames
    def render_scene(self, scene: Scene, workdir, progress=None):
        frames_dir = ensure_dir(Path(workdir) / f"frames_{scene.id}")
        n = max(2, int(round(scene.duration * self.script.fps)))
        fn_pack = self._pack_fn(scene.template)
        for i in range(n):
            t = i / self.script.fps
            svg = self.frame_svg(scene, t, fn_pack)
            cairosvg.svg2png(bytestring=svg.encode(),
                             write_to=str(frames_dir / f"f_{i:04d}.png"),
                             output_width=self.W, output_height=self.H)
            if progress and i % 48 == 0:
                progress(f"  [2d] {scene.id} frame {i}/{n}")
        return frames_dir, n

    def frame_svg(self, scene: Scene, t: float, fn_pack=None) -> str:
        W, H = self.W, self.H
        dur = max(scene.duration, 0.05)
        if fn_pack:
            fn, native = fn_pack
            tl = clamp(t * native / dur, 0, native - 1e-4)
            body = fn(tl)
        else:
            body = self._generic_body(scene, t, dur)
        title = scene.title or self.script.title
        if has_arabic(title):
            title = shape_ar(title)
            font = "Noto Naskh Arabic, DejaVu Sans"
            style = 'font-style="normal"'
        else:
            font = "DejaVu Sans"
            style = 'font-style="italic"'
        tr = self.camera_transform(scene.camera, t, dur)
        return (
            f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'xmlns="http://www.w3.org/2000/svg">'
            f'<rect width="{W}" height="{H}" fill="#000000"/>'
            f'<text x="{W / 2}" y="443" font-family="{font}" {style} '
            f'font-size="52" fill="#f5f2ea" text-anchor="middle" '
            f'letter-spacing="1">{xml_escape(title)}</text>'
            f'<g transform="translate(0,{PANEL_Y})">'
            f'<g transform="{tr}">{body}</g></g>'
            f'</svg>')

    # ------------------------------------------------------------ camera
    def camera_transform(self, cam, t: float, dur: float) -> str:
        cx, cy = self.W / 2, PANEL_Y + PANEL_H / 2
        p = ease(clamp(t / max(dur, 0.05), 0, 1))
        k = cam.strength
        push = 1.0
        dx = 0.0
        rot = 0.0
        if cam.move == "push_in":
            push = 1.0 + k * p
        elif cam.move == "pull_out":
            push = 1.0 + k * (1.0 - p)
        elif cam.move == "pan_left":
            dx = -44 * p
        elif cam.move == "pan_right":
            dx = 44 * p
        elif cam.move == "orbit":
            rot = 2.6 * p
            dx = 12 * p
        elif cam.move == "rotate":
            rot = 3.5 * p
        parts = []
        if push != 1.0:
            parts.append(f"translate({f(cx * (1 - push))},{f(cy * (1 - push))}) "
                         f"scale({f(push)})")
        if dx:
            parts.append(f"translate({f(dx)},0)")
        if rot:
            parts.append(f"rotate({f(rot)} {f(cx)} {f(cy)})")
        return " ".join(parts)

    # ------------------------------------------------------------ generic
    def _generic_body(self, scene: Scene, t: float, dur: float) -> str:
        """Warm generic composition for scripts without a pack template."""
        e = ease(clamp(t / dur, 0, 1))
        x = 120 + 480 * e
        return (
            f'<rect width="720" height="450" fill="#1d1d1f"/>'
            f'<circle cx="600" cy="110" r="72" fill="#ffd98a" opacity="0.9"/>'
            f'<circle cx="600" cy="110" r="104" fill="#ffd98a" opacity="0.25"/>'
            f'<rect y="376" width="720" height="74" fill="#c8bda9"/>'
            f'<rect y="376" width="720" height="6" fill="#a3947c"/>'
            f'<circle cx="{f(x)}" cy="322" r="26" fill="#eab68a"/>'
            f'<rect x="{f(x - 18)}" y="344" width="36" height="66" rx="14" '
            f'fill="#3d4657"/>'
            f'<rect x="{f(x - 18)}" y="344" width="36" height="14" rx="7" '
            f'fill="#c03a34"/>')

    # ------------------------------------------------------------ segment
    def render_segment(self, scene: Scene, workdir) -> str:
        frames_dir, n = self.render_scene(scene, workdir)
        from pipeline.common import encode_frames
        fade = 0.35 if scene.transition == "fade" else 0.0
        seg = Path(workdir) / f"seg_{scene.id}.mp4"
        encode_frames(frames_dir, self.script.fps, seg, count=n,
                      fade_in=fade, fade_out=0.3)
        return str(seg)
