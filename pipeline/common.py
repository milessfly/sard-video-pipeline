# -*- coding: utf-8 -*-
"""Shared utilities: script dataclasses, JSON I/O, ffmpeg helpers, easing.

The single data contract that flows through the 4 stages:

    Stage 1 (style+script)  ->  script.json
    Stage 2 (visual)        ->  work/frames_<scene>/f_*.png -> seg_<scene>.mp4
    Stage 3 (audio)         ->  work/vo_<scene>.mp3 + words_<scene>.json
    Stage 4 (assembly)      ->  final.mp4
"""
from __future__ import annotations

import json
import logging
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

LOG = logging.getLogger("sard")


# ---------------------------------------------------------------- easing
def clamp(x, a, b):
    return max(a, min(b, x))


def ease(p):
    p = clamp(p, 0.0, 1.0)
    return p * p * (3 - 2 * p)


def seg(t, a, b):
    """Eased progress of t within window [a, b], clamped 0..1."""
    if b <= a:
        return 1.0 if t >= a else 0.0
    return ease((t - a) / (b - a))


def lerp(a, b, p):
    return a + (b - a) * ease(p)


# ---------------------------------------------------------------- script model
@dataclass
class Camera:
    move: str = "push_in"       # push_in|pull_out|pan_left|pan_right|orbit|rotate|static
    angle: str = "eye_level"
    strength: float = 0.05


@dataclass
class Scene:
    id: str
    duration: float = 4.0
    visual_type: str = "2d_story"       # 2d_story | 2d_in_3d | motion_graphics
    assets: list = field(default_factory=list)
    motion: str = "walk_cycle"
    camera: Camera = field(default_factory=Camera)
    narration: str = ""
    voice: str = "ar-SA-HamedNeural"
    captions: bool = True
    bgm_mood: str = "warm"
    transition: str = "fade"            # fade | cut | none
    title: str = ""
    extras: dict = field(default_factory=dict)

    def __post_init__(self):
        if isinstance(self.camera, dict):
            self.camera = Camera(**{k: v for k, v in self.camera.items()
                                    if k in Camera.__dataclass_fields__})

    @property
    def template(self) -> str:
        """First asset token that looks like a style-pack template (pack/name)."""
        for a in self.assets:
            if "/" in a:
                return a
        return ""


@dataclass
class SceneScript:
    title: str = "untitled"
    resolution: list = field(default_factory=lambda: [720, 1280])
    fps: int = 24
    style_profile: str = "be_kind"
    narration_engine: str = "edge"      # edge | kokoro | silent
    captions_style: str = "karaoke"     # karaoke | plain | none
    bgm: str = "auto"                   # auto | off | path to wav/mp3
    scenes: list = field(default_factory=list)

    @classmethod
    def load(cls, path) -> "SceneScript":
        raw = load_json(path)
        meta = raw.get("meta", raw)
        scenes = []
        for s in raw.get("scenes", []):
            s = dict(s)
            cam = s.pop("camera", {}) or {}
            sc = Scene(**{k: v for k, v in s.items()
                          if k in Scene.__dataclass_fields__})
            sc.camera = Camera(**{k: v for k, v in cam.items()
                                  if k in Camera.__dataclass_fields__})
            scenes.append(sc)
        return cls(
            title=meta.get("title", "untitled"),
            resolution=meta.get("resolution", [720, 1280]),
            fps=meta.get("fps", 24),
            style_profile=meta.get("style_profile", "be_kind"),
            narration_engine=meta.get("narration_engine", "edge"),
            captions_style=meta.get("captions_style", "karaoke"),
            bgm=meta.get("bgm", "auto"),
            scenes=scenes)

    def to_dict(self) -> dict:
        return {
            "meta": {
                "title": self.title, "resolution": self.resolution,
                "fps": self.fps, "style_profile": self.style_profile,
                "narration_engine": self.narration_engine,
                "captions_style": self.captions_style, "bgm": self.bgm},
            "scenes": [{
                **{k: v for k, v in asdict(s).items() if k != "camera"},
                "camera": asdict(s.camera),
            } for s in self.scenes],
        }

    def save(self, path):
        save_json(self.to_dict(), path)

    def validate(self) -> list:
        problems = []
        if not self.scenes:
            problems.append("no scenes")
        total = 0.0
        for i, s in enumerate(self.scenes):
            if s.duration <= 0.05:
                problems.append(f"scene[{i}] duration too short")
            total += s.duration
        if total > 600:
            problems.append("video longer than 10 min")
        return problems

    @property
    def duration(self) -> float:
        return sum(s.duration for s in self.scenes)

    def layout_timing(self):
        t = 0.0
        for s in self.scenes:
            s.start = t
            t += s.duration


# Scene.start is not in the dataclass; add as dynamic attribute storage
def _scene_start(self):
    return getattr(self, "_start", None)


def _scene_start_set(self, v):
    self._start = v


Scene.start = property(_scene_start, _scene_start_set)


# ---------------------------------------------------------------- json io
def save_json(obj, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
    return path


def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- ffmpeg
def run(cmd, check=True, timeout=None, **kw) -> subprocess.CompletedProcess:
    cmd = [str(c) for c in cmd]
    LOG.debug("$ %s", " ".join(cmd))
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)
    if check and p.returncode != 0:
        raise RuntimeError(f"cmd failed: {' '.join(cmd)}\n{p.stderr[-1500:]}")
    return p


def probe_duration(path) -> float:
    try:
        p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", path])
        return float(p.stdout.strip())
    except Exception:
        return 0.0


def encode_frames(frames_dir, fps, out_mp4, first=0, count=None, crf=18,
                  preset="veryfast", fade_in=0.0, fade_out=0.0) -> Path:
    """PNG frames -> h264 mp4.  Per-scene chunks keep memory low (OOM-safe)."""
    frames_dir = Path(frames_dir)
    if count is None:
        count = len(list(frames_dir.glob("f_*.png")))
    if count == 0:
        raise RuntimeError(f"no frames in {frames_dir}")
    vf = []
    if fade_in > 0:
        vf.append(f"fade=t=in:st=0:d={fade_in:.2f}")
    if fade_out > 0:
        vf.append(f"fade=t=out:st={max(count / fps - fade_out, 0):.2f}:d={fade_out:.2f}")
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps),
           "-start_number", str(first), "-i", str(frames_dir / "f_%04d.png"),
           "-frames:v", str(count)]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-an", str(out_mp4)]
    run(cmd)
    return Path(out_mp4)


def ensure_dir(p) -> Path:
    p = Path(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


def has_arabic(text: str) -> bool:
    return any("\u0600" <= c <= "\u06FF" for c in text or "")


def shape_ar(text: str) -> str:
    """Arabic shaping + bidi for SVG text (cairosvg has no harfbuzz)."""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except ImportError:
        return text


def xml_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
