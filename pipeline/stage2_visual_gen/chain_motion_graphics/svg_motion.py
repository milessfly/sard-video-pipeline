# -*- coding: utf-8 -*-
"""Motion graphics backend (local, SVG): kinetic typography, animated bar
charts, checklist cards, big counters — data-driven from scene.extras:

    extras: {
      "mg_type": "kinetic" | "chart" | "cards" | "counter",
      "title": "...", "subtitle": "...",
      "chart": {"labels": [...], "values": [...], "unit": "%"},
      "cards": ["...", "..."],
      "count_to": 42, "count_label": "..."
    }

Manim generator (manim_generator.py) covers the same vocabulary when the
manim package is installed; the router falls back here otherwise.
"""
from __future__ import annotations

from pathlib import Path

import cairosvg

from pipeline.common import (LOG, Scene, SceneScript, clamp, ease, ensure_dir,
                             encode_frames, has_arabic, shape_ar, xml_escape)


class MotionGraphicsBackend:
    name = "mg_svg"

    def __init__(self, script: SceneScript):
        self.script = script
        self.W, self.H = script.resolution

    def render_scene(self, scene: Scene, workdir, progress=None):
        frames_dir = ensure_dir(Path(workdir) / f"frames_{scene.id}")
        n = max(2, int(round(scene.duration * self.script.fps)))
        for i in range(n):
            t = i / self.script.fps
            svg = self.frame_svg(scene, t)
            cairosvg.svg2png(bytestring=svg.encode(),
                             write_to=str(frames_dir / f"f_{i:04d}.png"),
                             output_width=self.W, output_height=self.H)
            if progress and i % 48 == 0:
                progress(f"  [mg] {scene.id} frame {i}/{n}")
        return frames_dir, n

    def render_segment(self, scene: Scene, workdir) -> str:
        frames_dir, n = self.render_scene(scene, workdir)
        fade = 0.35 if scene.transition == "fade" else 0.0
        seg = Path(workdir) / f"seg_{scene.id}.mp4"
        encode_frames(frames_dir, self.script.fps, seg, count=n,
                      fade_in=fade, fade_out=0.3)
        return str(seg)

    # ------------------------------------------------------------- frame
    def frame_svg(self, scene: Scene, t: float) -> str:
        W, H = self.W, self.H
        extras = scene.extras or {}
        mg_type = extras.get("mg_type", "kinetic")
        body = getattr(self, f"_mg_{mg_type}", self._mg_kinetic)(scene, t,
                                                                 extras)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" '
                f'height="{H}">'
                f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0" stop-color="#0c1220"/>'
                f'<stop offset="1" stop-color="#1c2a44"/></linearGradient>'
                f'</defs>'
                f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'
                f'<circle cx="120" cy="220" r="150" fill="#f2b722" opacity="0.07"/>'
                f'<circle cx="620" cy="1020" r="190" fill="#2dd4bf" opacity="0.06"/>'
                f'{body}</svg>')

    def _txt(self, text, x, y, size, fill="#fff", anchor="middle",
             weight=None, opacity=1.0) -> str:
        if has_arabic(text):
            text = shape_ar(text)
        w = f' font-weight="{weight}"' if weight else ""
        o = f' opacity="{opacity:.2f}"' if opacity < 1 else ""
        font = ("Noto Naskh Arabic, DejaVu Sans" if has_arabic(text)
                else "DejaVu Sans")
        return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}"'
                f' fill="{fill}" text-anchor="{anchor}"{w}{o}>'
                f'{xml_escape(text)}</text>')

    # ------------------------------------------------------------- types
    def _mg_kinetic(self, scene, t, ex):
        title = ex.get("title") or scene.title or self.script.title
        subtitle = ex.get("subtitle", "")
        words = title.split()
        parts = []
        y = self.H // 2 - 60
        for i, word in enumerate(words):
            a = ease(clamp((t - i * 0.22) / 0.5, 0, 1))
            if a > 0.02:
                parts.append(self._txt(word, self.W / 2, y + 26 * (1 - a), 68,
                                       "#f5f2ea", weight="bold", opacity=a))
            y += 88
        ua = ease(clamp((t - len(words) * 0.22 - 0.2) / 0.6, 0, 1))
        uw = 300 * ua
        if uw > 2:
            parts.append(f'<rect x="{(self.W - uw) / 2:.0f}" y="{y - 22}" '
                         f'width="{uw:.0f}" height="7" fill="#f2b722" rx="3"/>')
        sa = ease(clamp((t - len(words) * 0.22 - 0.6) / 0.6, 0, 1))
        if subtitle and sa > 0.02:
            parts.append(self._txt(subtitle, self.W / 2, y + 52, 38,
                                   "#c9c2b4", opacity=sa))
        return "".join(parts)

    def _mg_chart(self, scene, t, ex):
        data = ex.get("chart", {"labels": ["A", "B", "C"],
                                "values": [0.3, 0.6, 0.9]})
        values = [clamp(float(v), 0, 1) for v in data.get("values", [0.5])]
        labels = data.get("labels", [""] * len(values))
        unit = data.get("unit", "")
        parts = []
        if ex.get("title"):
            parts.append(self._txt(ex["title"], self.W / 2, 300, 46, "#f5f2ea",
                                   weight="bold"))
        base_y, top_y = 940, 460
        for g in range(1, 4):
            gy = base_y - (base_y - top_y) * g / 4
            parts.append(f'<line x1="110" y1="{gy}" x2="{self.W - 110}" '
                         f'y2="{gy}" stroke="#fff" opacity="0.10"/>')
        bw, gap = 108, 62
        total = len(values) * bw + (len(values) - 1) * gap
        x0 = (self.W - total) / 2
        for i, v in enumerate(values):
            e = ease(clamp((t - 0.3 - i * 0.35) / 0.7, 0, 1))
            bh = (base_y - top_y) * v * e
            x = x0 + i * (bw + gap)
            parts.append(f'<rect x="{x:.0f}" y="{base_y - bh:.0f}" width="{bw}" '
                         f'height="{bh:.1f}" fill="#f2b722" rx="14" '
                         f'opacity="{0.45 + 0.55 * e:.2f}"/>')
            if e > 0.15:
                shown = int(round(v * 100 * e))
                parts.append(self._txt(f"{shown}{unit}", x + bw / 2,
                                       base_y - bh - 26, 32, "#f2b722",
                                       weight="bold"))
                if i < len(labels):
                    parts.append(self._txt(str(labels[i]), x + bw / 2,
                                           base_y + 44, 30, "#9aa7bd"))
        parts.append(f'<line x1="100" y1="{base_y}" x2="{self.W - 100}" '
                     f'y2="{base_y}" stroke="#9aa7bd" stroke-width="2.5" '
                     f'opacity="0.6"/>')
        return "".join(parts)

    def _mg_cards(self, scene, t, ex):
        cards = ex.get("cards", ["item 1", "item 2"])
        parts = []
        if ex.get("title"):
            parts.append(self._txt(ex["title"], self.W / 2, 260, 44, "#f5f2ea",
                                   weight="bold"))
        for i, card in enumerate(cards[:5]):
            e = ease(clamp((t - 0.35 - i * 0.5) / 0.5, 0, 1))
            if e <= 0.02:
                continue
            dx = 240 * (1 - e)
            y = 380 + i * 150
            parts.append(f'<g opacity="{0.96 * e:.2f}">'
                         f'<rect x="{90 + dx:.0f}" y="{y}" width="540" '
                         f'height="104" rx="20" fill="#1a2438"/>'
                         f'<circle cx="{150 + dx:.0f}" cy="{y + 52}" r="24" '
                         f'fill="#2dd4bf"/>'
                         f'<path d="M{138 + dx:.0f} {y + 52} l9 9 l17 -18" '
                         f'stroke="#0d1520" stroke-width="5" fill="none" '
                         f'stroke-linecap="round"/></g>')
            if e > 0.3:
                parts.append(self._txt(card, 150 + 205 + dx, y + 62, 30,
                                       "#f5f2ea"))
        return "".join(parts)

    def _mg_counter(self, scene, t, ex):
        target = int(ex.get("count_to", 100))
        label = ex.get("count_label", "")
        dur = max(scene.duration, 0.1)
        e = ease(clamp(t / (dur * 0.7), 0, 1))
        shown = int(round(target * e))
        parts = [self._txt(str(shown), self.W / 2, self.H / 2, 150, "#f2b722",
                           weight="bold")]
        la = ease(clamp((t - dur * 0.4) / 0.6, 0, 1))
        if label and la > 0.02:
            parts.append(self._txt(label, self.W / 2, self.H / 2 + 110, 40,
                                   "#f5f2ea", opacity=la))
        return "".join(parts)
