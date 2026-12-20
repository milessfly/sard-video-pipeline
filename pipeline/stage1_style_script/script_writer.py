# -*- coding: utf-8 -*-
"""Stage 1c — scene script writer: shots + narration -> script.json."""
from __future__ import annotations

from pipeline.common import LOG, Scene, SceneScript, save_json

# Camera moves suggested per shot index for a storybook feel
DEFAULT_MOVES = ["push_in", "static", "push_in", "pan_right",
                 "push_in", "orbit", "pull_out"]


def build_script(shots, narrations=None, title="", visual_type="2d_story",
                 fps=24, resolution=(720, 1280), style_profile="be_kind",
                 pack_prefix="be_kind") -> SceneScript:
    """shots: [(t0,t1)]; narrations: per-shot text or None (placeholders)."""
    scenes = []
    for i, (t0, t1) in enumerate(shots):
        narration = (narrations[i] if narrations and i < len(narrations) else "")
        scenes.append(Scene(
            id=f"s{i + 1}",
            duration=round(t1 - t0, 2),
            visual_type=visual_type,
            assets=[f"{pack_prefix}/s{i + 1}"],
            motion="walk_cycle",
            camera={"move": DEFAULT_MOVES[i % len(DEFAULT_MOVES)]},
            narration=narration))
    script = SceneScript(title=title, fps=fps, resolution=list(resolution),
                         style_profile=style_profile, scenes=scenes)
    problems = script.validate()
    if problems:
        LOG.warning("script validation: %s", problems)
    return script


def write_script(script: SceneScript, path) -> str:
    script.save(path)
    LOG.info("script written: %s (%d scenes, %.1fs)", path,
             len(script.scenes), script.duration)
    return str(path)


def load_narration_lines(path) -> list:
    from pathlib import Path
    return [ln.strip() for ln in Path(path).read_text(encoding="utf-8").splitlines()
            if ln.strip()]
