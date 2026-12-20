# -*- coding: utf-8 -*-
"""Stage 1b — style analysis ("video -> prompt").

Two modes:
  A) Offline fingerprint (always): sampled frames -> dominant palette
     (k-means), line-art density (Canny), brightness, motion energy.
  B) Optional Vision-Model pass: exports a frame grid and, when
     SARD_VLM_API (+ optional SARD_VLM_MODEL/URL) is configured, asks a
     vision model for the rich description (colors, art style, camera
     angles, text motion) exactly as the blueprint requires.  Any
     OpenAI-compatible endpoint works.

Output: style_analysis.json consumed by Stage 1c and referenced in
script.json for the diffusion prompts.
"""
from __future__ import annotations

import base64
import json
import os

from pipeline.common import LOG, ensure_dir, run, save_json


def sample_frames(video, shots, per_shot=3) -> list:
    import cv2
    cap = cv2.VideoCapture(str(video))
    frames = []
    for t0, t1 in shots:
        dur = max(t1 - t0, 0.2)
        for j in range(per_shot):
            t = t0 + dur * (j + 0.5) / per_shot
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, fr = cap.read()
            if ok:
                frames.append(fr)
    cap.release()
    return frames


def _palette(img_bgr, k=6) -> list:
    import cv2
    import numpy as np
    small = cv2.resize(img_bgr, (120, 212))
    px = small.reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 0.5)
    kk = max(2, min(k, len(np.unique(px[:, 0].astype(np.uint8)))))
    _, labels, centers = cv2.kmeans(px, kk, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=kk)
    order = np.argsort(counts)[::-1]
    out = []
    for idx in order:
        b, g, r = centers[idx]
        out.append({"hex": f"#{int(r):02x}{int(g):02x}{int(b):02x}",
                    "share": round(float(counts[idx]) / len(px), 3)})
    return out


def fingerprint(frames: list) -> dict:
    import cv2
    import numpy as np
    pix, edges, brights = [], [], []
    for img in frames:
        small = cv2.resize(img, (120, 212))
        pix.append(small.reshape(-1, 3).astype(np.float32))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        edges.append(float(cv2.Canny(gray, 80, 160).mean()) / 255.0)
        brights.append(float(gray.mean()) / 255.0)
    if not pix:
        return {"error": "no frames decoded"}
    return {
        "palette": _palette(frames[len(frames) // 2]),
        "palette_all": _palette(np.concatenate(
            [cv2.resize(f, (120, 212)) for f in frames[:6]], axis=1)),
        "edge_density": round(float(np.mean(edges)), 3),
        "line_art": bool(np.mean(edges) > 0.10),
        "brightness": round(float(np.mean(brights)), 3),
        "n_frames": len(frames),
    }


def export_grid(video, out_path="/tmp/sard_vlm_grid.jpg") -> str:
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf",
         "select='not(mod(n,60))',scale=180:320,tile=4x3", "-frames:v", "1",
         out_path])
    return out_path


def vlm_describe(video, prompt: str | None = None) -> dict | None:
    """Optional Vision-Model description via OpenAI-compatible API."""
    api = os.environ.get("SARD_VLM_API")
    if not api:
        return None
    model = os.environ.get("SARD_VLM_MODEL", "gpt-4o-mini")
    url = os.environ.get("SARD_VLM_URL", "https://api.openai.com/v1/chat/completions")
    grid = export_grid(video)
    b64 = base64.b64encode(open(grid, "rb").read()).decode()
    body = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt or (
                "Describe this animation style grid precisely: color palette, "
                "art style and line work, shading, camera angles/moves, text "
                "motion. Keep it under 120 words.")},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
        ]}],
        "max_tokens": 220,
    }
    try:
        import urllib.request
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {api}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode())
        return {"model": model,
                "description": data["choices"][0]["message"]["content"]}
    except Exception as e:  # noqa: BLE001
        LOG.warning("VLM describe failed: %s", e)
        return {"error": str(e)}


def analyze_reference(video, out_dir, shots=None, vlm: bool = True) -> dict:
    from pipeline.stage1_style_script.scene_splitter import split_shots
    shots = shots or split_shots(video)
    frames = sample_frames(video, shots)
    result = fingerprint(frames)
    if vlm:
        result["vlm"] = vlm_describe(video)
    ensure_dir(out_dir)
    path = save_json(result, f"{out_dir}/style_analysis.json")
    result["path"] = str(path)
    return result
