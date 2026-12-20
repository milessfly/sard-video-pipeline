# -*- coding: utf-8 -*-
"""Stage 1a — shot splitting with PySceneDetect (ffmpeg fallback)."""
from __future__ import annotations

import re

from pipeline.common import LOG, probe_duration, run, save_json


def split_shots(video, threshold: float = 27.0) -> list:
    """Return [(start_sec, end_sec), ...] using PySceneDetect ContentDetector,
    falling back to ffmpeg scene-score parsing when unavailable."""
    try:
        from scenedetect import ContentDetector, detect
        scene_list = detect(str(video), ContentDetector(threshold=threshold))
        shots = [(s[0].get_seconds(), s[1].get_seconds()) for s in scene_list]
        if shots:
            LOG.info("PySceneDetect: %d shots", len(shots))
            return shots
    except ImportError:
        LOG.warning("PySceneDetect missing — ffmpeg scene fallback")
    total = probe_duration(video) or 0.0
    if total <= 0:
        raise RuntimeError(f"cannot probe duration: {video}")
    p = run(["ffmpeg", "-i", str(video), "-vf",
             "select='gt(scene,0.3)',showinfo", "-f", "null", "-"], check=False)
    cuts = [float(m) for m in re.findall(r"pts_time:([\d.]+)", p.stderr or "")]
    bounds = [0.0] + [c for c in cuts if 0.5 < c < total - 0.5] + [total]
    return [(round(a, 2), round(b, 2)) for a, b in zip(bounds, bounds[1:])
            if b - a >= 0.5]


def analyze_video_shots(video, out_dir, threshold=27.0) -> dict:
    shots = split_shots(video, threshold)
    out = save_json({"video": str(video), "shots": shots},
                    f"{out_dir}/shots.json")
    return {"shots": shots, "path": str(out)}
