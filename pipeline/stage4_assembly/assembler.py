# -*- coding: utf-8 -*-
"""Stage 4 — auto-assembly (FFmpeg): concat segments -> narration track ->
ducked BGM -> optional karaoke burn -> H.264+AAC faststart MP4.
"""
from __future__ import annotations

from pathlib import Path

from pipeline.common import LOG, SceneScript, ensure_dir, run


def concat_segments(segments: list, out_mp4) -> str:
    lst = Path(out_mp4).with_suffix(".concat.txt")
    with open(lst, "w") as fh:
        for s in segments:
            fh.write(f"file '{Path(s).resolve()}'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(lst), "-c", "copy", str(out_mp4)])
    return str(out_mp4)


def mux(video, audio_wav, out_mp4) -> str:
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio_wav),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(out_mp4)])
    return str(out_mp4)


def assemble(script: SceneScript, segments: list, tts_info: list, workdir,
             out_mp4, ass_path: str | None = None, bgm: str = "auto",
             bgm_gain: float = 0.22) -> str:
    work = ensure_dir(workdir)
    video = concat_segments(segments, work / "video_full.mp4")

    from pipeline.stage3_audio_captions.audio_mixer import build_vo_track
    vo = build_vo_track(script, tts_info, work / "vo_track.wav")

    audio = vo
    if bgm == "auto":
        from pipeline.stage3_audio_captions.audio_mixer import generate_pad
        mood = script.scenes[0].bgm_mood if script.scenes else "warm"
        bgm_path = generate_pad(work / "bgm_pad.wav", script.duration,
                                mood=mood)
    elif bgm and bgm != "off" and Path(bgm).exists():
        bgm_path = bgm
    else:
        bgm_path = None
    if bgm_path:
        from pipeline.stage3_audio_captions.audio_mixer import duck_and_mix
        audio = duck_and_mix(vo, bgm_path, work / "audio_final.wav",
                             gain=bgm_gain)

    if ass_path:
        from pipeline.stage3_audio_captions.whisper_captions import \
            burn_captions
        video = burn_captions(video, ass_path, work / "video_captioned.mp4")

    final = mux(video, audio, out_mp4)
    LOG.info("[stage4] final: %s", final)
    return final
