# -*- coding: utf-8 -*-
"""Pseudo-3D backend (local): 2D character inside a 3D-feeling world.

Renders with OpenCV only (no Blender/GPU needed):
  * sky gradient + sun glow
  * two parallax skyline layers (windows lit)
  * perspective ground grid converging to the vanishing point
  * 2D character billboard (transparent PNG from the SVG library) with
    dolly scale + vertical bob + ground shadow
  * camera: push_in (dolly scale), pan (skylines shift at different rates),
    orbit (grid angle + character sway), static

True 3D path (bpy script via blender_scene.py) is used automatically when
the blender binary exists.
"""
from __future__ import annotations

import math
from pathlib import Path

import cairosvg
import cv2
import numpy as np

from pipeline.common import (LOG, Scene, SceneScript, clamp, ease, ensure_dir,
                             encode_frames)


class Pseudo3DBackend:
    name = "pseudo3d"

    def __init__(self, script: SceneScript):
        self.script = script
        self.W, self.H = script.resolution

    # ------------------------------------------------------------- assets
    def _character_png(self, pose="walk") -> np.ndarray:
        from pipeline.stage2_visual_gen.chain_2d_story.library import gentleman
        body = gentleman(x=0, y=0, s=1.5, facing=1,
                         phase=0.35 if pose == "walk" else None,
                         umbrella="closed", coffee=False)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="280" '
               f'height="400" viewBox="-140 -360 280 400"><g>{body}</g></svg>')
        png = cairosvg.svg2png(bytestring=svg.encode(), output_width=280,
                               output_height=400)
        return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)

    # ------------------------------------------------------------- frames
    def render_scene(self, scene: Scene, workdir, progress=None):
        frames_dir = ensure_dir(Path(workdir) / f"frames_{scene.id}")
        n = max(2, int(round(scene.duration * self.script.fps)))
        char = self._character_png()
        for i in range(n):
            t = i / self.script.fps
            img = self.frame_bgr(scene, t, char)
            cv2.imwrite(str(frames_dir / f"f_{i:04d}.png"), img,
                        [cv2.IMWRITE_PNG_COMPRESSION, 4])
            if progress and i % 48 == 0:
                progress(f"  [pseudo3d] {scene.id} frame {i}/{n}")
        return frames_dir, n

    def render_segment(self, scene: Scene, workdir) -> str:
        frames_dir, n = self.render_scene(scene, workdir)
        fade = 0.35 if scene.transition == "fade" else 0.0
        seg = Path(workdir) / f"seg_{scene.id}.mp4"
        encode_frames(frames_dir, self.script.fps, seg, count=n,
                      fade_in=fade, fade_out=0.3)
        return str(seg)

    # ------------------------------------------------------------- frame
    def frame_bgr(self, scene: Scene, t: float, char: np.ndarray) -> np.ndarray:
        H, W = self.H, self.W
        dur = max(scene.duration, 0.05)
        p = ease(clamp(t / dur, 0, 1))
        img = self._sky()
        horizon = int(H * 0.64)
        # parallax skylines
        self._skyline(img, horizon + 6, offset=int(-70 * p), base=(36, 30, 26),
                      hmin=80, hmax=170, seed=3)
        self._skyline(img, horizon + 26, offset=int(-170 * p), base=(26, 21, 19),
                      hmin=130, hmax=250, seed=7)
        # ground
        cv2.rectangle(img, (0, horizon), (W, H), (44, 36, 31), -1)
        self._ground_grid(img, horizon, t, scene.camera.move, p)
        # character billboard
        char2 = self._maybe_second_character(scene)
        self._billboard(img, char, t, p, cx=int(W * 0.5),
                        feet=int(H * 0.86), base_scale=1.0)
        if char2 is not None:
            self._billboard(img, char2, t + 0.3, p, cx=int(W * 0.72),
                            feet=int(H * 0.84), base_scale=0.8)
        self._vignette(img)
        return img

    # ------------------------------------------------------------- parts
    def _sky(self) -> np.ndarray:
        H, W = self.H, self.W
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
               f'height="{H}">'
               f'<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1">'
               f'<stop offset="0" stop-color="#141f33"/>'
               f'<stop offset="0.55" stop-color="#31485f"/>'
               f'<stop offset="1" stop-color="#b97a4e"/></linearGradient>'
               f'<radialGradient id="sun" cx="50%" cy="50%" r="50%">'
               f'<stop offset="0" stop-color="#ffd98a"/>'
               f'<stop offset="0.6" stop-color="#f2b95a" stop-opacity="0.7"/>'
               f'<stop offset="1" stop-color="#f2b95a" stop-opacity="0"/>'
               f'</radialGradient></defs>'
               f'<rect width="{W}" height="{H}" fill="url(#s)"/>'
               f'<circle cx="{int(W * 0.74)}" cy="{int(H * 0.34)}" r="150" '
               f'fill="url(#sun)"/>'
               f'<circle cx="{int(W * 0.74)}" cy="{int(H * 0.34)}" r="56" '
               f'fill="#ffd98a" opacity="0.9"/></svg>')
        png = cairosvg.svg2png(bytestring=svg.encode(), output_width=W,
                               output_height=H)
        return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)

    def _skyline(self, img, horizon, offset, base, hmin, hmax, seed=3):
        import random
        rnd = random.Random(seed)
        x = -120
        while x < self.W + 120:
            bw = rnd.randint(60, 130)
            bh = rnd.randint(hmin, hmax)
            x0 = x + offset
            cv2.rectangle(img, (x0, horizon - bh), (x0 + bw, horizon), base, -1)
            for wy in range(horizon - bh + 12, horizon - 14, 26):
                for wx in range(x0 + 8, x0 + bw - 10, 22):
                    if rnd.random() < 0.30:
                        cv2.rectangle(img, (wx, wy), (wx + 7, wy + 11),
                                      (140, 205, 255), -1)
            x += bw + rnd.randint(6, 26)

    def _ground_grid(self, img, horizon, t, move, p):
        H, W = self.H, self.W
        vp = (W // 2, horizon)
        drift = (t * 90) % 160
        sway = math.sin(2 * math.pi * p) * 30 if move == "orbit" else 0
        for k in range(-6, 7):
            x_end = int(W / 2 + k * 160 - drift + sway)
            cv2.line(img, vp, (x_end, H), (72, 60, 50), 2)
        for j in range(1, 9):
            f = ((j + (t * 0.6) % 1.0) / 8) ** 1.8
            y = horizon + int((H - horizon) * min(f, 1.0))
            cv2.line(img, (0, y), (W, y), (72, 60, 50), 1)

    def _maybe_second_character(self, scene: Scene):
        if not any(a.startswith("lady") for a in scene.assets):
            return None
        from pipeline.stage2_visual_gen.chain_2d_story.library import lady
        body = lady(x=0, y=0, s=1.5, facing=-1, phase=None, bag=True)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="280" '
               f'height="400" viewBox="-140 -360 280 400"><g>{body}</g></svg>')
        png = cairosvg.svg2png(bytestring=svg.encode(), output_width=280,
                               output_height=400)
        return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)

    def _billboard(self, img, char_bgra, t, p, cx, feet, base_scale=1.0):
        scale = base_scale * (0.9 + 0.35 * p)
        cw = max(2, int(char_bgra.shape[1] * scale))
        ch = max(2, int(char_bgra.shape[0] * scale))
        char = cv2.resize(char_bgra, (cw, ch), interpolation=cv2.INTER_AREA)
        bob = int(4 * abs(math.sin(t * 2 * math.pi * 1.15)))
        x0 = int(cx - cw / 2)
        y0 = int(feet - ch) + bob
        self._alpha_paste(img, char, x0, y0)
        shadow = img.copy()
        feet_y = feet + bob + 6
        cv2.ellipse(shadow, (cx, feet_y), (int(cw * 0.30), 15), 0, 0, 360,
                    (12, 9, 7), -1)
        cv2.addWeighted(shadow, 0.4, img, 0.6, 0, img)

    def _alpha_paste(self, img, fg, x0, y0):
        H, W = img.shape[:2]
        fh, fw = fg.shape[:2]
        sx = max(0, -x0)
        sy = max(0, -y0)
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(W, x0 + (fw - sx)), min(H, y0 + (fh - sy))
        if x1 <= x0 or y1 <= y0:
            return
        roi = img[y0:y1, x0:x1].astype(np.float32)
        patch = fg[sy:sy + (y1 - y0), sx:sx + (x1 - x0)].astype(np.float32)
        a = patch[:, :, 3:4] / 255.0
        img[y0:y1, x0:x1] = (patch[:, :, :3] * a + roi * (1 - a)).astype(np.uint8)

    def _vignette(self, img, strength=0.35):
        H, W = img.shape[:2]
        mask = np.zeros((H, W), np.float32)
        cv2.ellipse(mask, (W // 2, H // 2), (int(W * 0.62), int(H * 0.55)),
                    0, 0, 360, 255, -1)
        mask = cv2.GaussianBlur(mask, (0, 0), 110)
        dark = (img.astype(np.float32) * (1 - strength)).astype(np.uint8)
        m3 = (mask / 255.0)[..., None]
        img[:] = (img.astype(np.float32) * m3 +
                  dark.astype(np.float32) * (1 - m3)).astype(np.uint8)
