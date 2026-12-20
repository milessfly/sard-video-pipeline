# -*- coding: utf-8 -*-
"""GPU adapter — ComfyUI client for 2D story generation.

Talks to a ComfyUI server (COMFYUI_URL env, default http://127.0.0.1:8188):
  POST /prompt  (workflow from config/workflows/animatediff_ipadapter.json,
                 tokens __PROMPT__/__FRAMES__/__FPS__/__WIDTH__/__HEIGHT__/__SEED__)
  GET  /history/{id}  -> poll
  GET  /view          -> download output frames/video

The blueprint stack runs on the GPU host: AnimateDiff (or CogVideoX /
Wan2.1 via the same injection mechanism) + IP-Adapter with a character
reference image for cross-scene character consistency.
"""
from __future__ import annotations

import json
import os
import random
import time
import urllib.parse
import urllib.request
from pathlib import Path

from pipeline.common import LOG, Scene, SceneScript, ensure_dir, run

WORKFLOW_PATH = Path(__file__).parents[3] / "config" / "workflows" / "animatediff_ipadapter.json"


class ComfyUIBackend:
    name = "comfyui"

    def __init__(self, script: SceneScript):
        self.script = script
        self.url = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
        self.timeout = int(os.environ.get("SARD_COMFY_TIMEOUT", "1800"))

    # ------------------------------------------------------------- plumbing
    def available(self) -> bool:
        try:
            self._get("/system_stats")
            return True
        except Exception:
            return False

    def _get(self, path):
        with urllib.request.urlopen(self.url + path, timeout=10) as r:
            return json.loads(r.read().decode())

    def _post(self, path, payload) -> dict:
        req = urllib.request.Request(
            self.url + path, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())

    def _download(self, item: dict, dest) -> str:
        q = urllib.parse.urlencode({"filename": item["filename"],
                                    "subfolder": item.get("subfolder", ""),
                                    "type": item.get("type", "output")})
        dest = str(dest)
        urllib.request.urlretrieve(f"{self.url}/view?{q}", dest)
        return dest

    # ------------------------------------------------------------- render
    def render_scene(self, scene: Scene, workdir):
        if not self.available():
            raise RuntimeError(
                f"ComfyUI host {self.url} unreachable. Set COMFYUI_URL to a "
                "running GPU server (see docs/GPU_SETUP.md), or let the "
                "router fall back to procedural_2d.")
        workdir = ensure_dir(workdir)
        n_frames = max(16, min(97, int(round(scene.duration * self.script.fps))))
        wf = self._load_workflow(scene, n_frames)
        LOG.info("[comfyui] queueing %s (%d frames)", scene.id, n_frames)
        resp = self._post("/prompt", {"prompt": wf})
        prompt_id = resp["prompt_id"]
        t0 = time.time()
        outputs = None
        while time.time() - t0 < self.timeout:
            hist = self._get(f"/history/{prompt_id}")
            if prompt_id in hist and hist[prompt_id].get("outputs"):
                outputs = hist[prompt_id]["outputs"]
                break
            time.sleep(3)
        if outputs is None:
            raise TimeoutError(f"ComfyUI job {prompt_id} timed out")
        saved = []
        for node_out in outputs.values():
            for key in ("gifs", "images", "videos"):
                for item in node_out.get(key, []):
                    saved.append(self._download(
                        item, workdir / f"comfy_{scene.id}_{len(saved):02d}"))
        if not saved:
            raise RuntimeError("ComfyUI produced no outputs")
        frames_dir = ensure_dir(workdir / f"frames_{scene.id}")
        n = 0
        first = saved[0]
        if str(first).endswith(".png"):
            import shutil
            for src in sorted(Path(s) for s in saved):
                shutil.copy(src, frames_dir / f"f_{n:04d}.png")
                n += 1
        else:
            run(["ffmpeg", "-y", "-v", "error", "-i", first,
                 str(frames_dir / "f_%04d.png")])
            n = len(list(frames_dir.glob("f_*.png")))
        return frames_dir, n

    def _load_workflow(self, scene: Scene, n_frames: int) -> dict:
        wf = json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))
        pos = scene.extras.get("prompt") or (
            f"{scene.narration or scene.motion}, {scene.motion.replace('_', ' ')}, "
            "flat 2d vector storybook illustration, warm palette, clean shapes, "
            "wholesome, high quality, centered composition")
        tokens = {"__PROMPT__": pos,
                  "__FRAMES__": str(n_frames),
                  "__FPS__": str(self.script.fps),
                  "__WIDTH__": str(self.script.resolution[0]),
                  "__HEIGHT__": str(self.script.resolution[1]),
                  "__SEED__": str(random.randint(0, 2 ** 31 - 1))}
        raw = json.dumps(wf)
        for k, v in tokens.items():
            raw = raw.replace(f'"{k}"', f'"{v}"')
        return json.loads(raw)
