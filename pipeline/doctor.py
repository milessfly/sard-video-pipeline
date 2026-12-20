# -*- coding: utf-8 -*-
"""Environment capability audit (اكتشف) — prints JSON of what can run here."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess


def _importable(mod: str) -> bool:
    try:
        return importlib.util.find_spec(mod) is not None
    except Exception:
        return False


def _bin(name: str) -> bool:
    return bool(shutil.which(name) or os.environ.get(f"{name.upper()}_BIN"))


def _libass() -> bool:
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                           capture_output=True, text=True, timeout=15)
        return " ass " in p.stdout
    except Exception:
        return False


def _comfyui() -> bool:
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


def audit() -> dict:
    caps = {
        "ffmpeg": _bin("ffmpeg"),
        "libass_burn": _libass(),
        "scenedetect": _importable("scenedetect"),
        "cairosvg": _importable("cairosvg"),
        "opencv": _importable("cv2"),
        "numpy": _importable("numpy"),
        "edge_tts": _importable("edge_tts"),
        "arabic_shaping": _importable("arabic_reshaper") and _importable("bidi"),
        "moviepy": _importable("moviepy"),
        "gpu_cuda": _cuda(),
        "comfyui_host": _comfyui(),
        "blender": _bin("blender"),
        "manim": _importable("manim"),
        "kokoro": _importable("kokoro"),
        "whisperx": _importable("whisperx"),
        "torch": _importable("torch"),
        "diffusers": _importable("diffusers"),
    }
    caps["chain_2d_story_local"] = caps["cairosvg"]
    caps["chain_2d_in_3d_local"] = caps["opencv"]
    caps["chain_motion_graphics_local"] = caps["cairosvg"]
    caps["narration"] = ("edge" if caps["edge_tts"] else
                         "kokoro" if caps["kokoro"] else "silent")
    return caps


def _cuda() -> bool:
    try:
        import torch
        return bool(torch.cuda.is_available())
    except Exception:
        return False


def report() -> str:
    caps = audit()
    ar = {
        "chain_2d_story_local": "سلسلة 2D محلية (SVG إجرائي)",
        "chain_2d_in_3d_local": "سلسلة 2D-في-3D محلية (OpenCV)",
        "chain_motion_graphics_local": "سلسلة موشن جرافيك محلية",
    }
    lines = []
    for k, v in caps.items():
        mark = "✅" if v else "—"
        note = f"  ({ar[k]})" if k in ar and v else ""
        lines.append(f"{mark} {k}{note}")
    if not caps["gpu_cuda"] and not caps["comfyui_host"]:
        lines.append("— GPU: غير متوفر → خلفيات الانتشار تعمل كمحولات لخادم ComfyUI؛ "
                     "المسار المحلي المجرّب سيعمل تلقائياً")
    return "\n".join(lines)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
