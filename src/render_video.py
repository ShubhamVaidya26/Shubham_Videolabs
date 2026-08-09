import logging
import random
import subprocess
from pathlib import Path

import config

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


def _pick_background():
    gameplays_dir = Path(config.GAMEPLAYS_DIR)
    clips = [p for p in gameplays_dir.glob("*") if p.suffix.lower() in VIDEO_EXTENSIONS] if gameplays_dir.is_dir() else []
    if not clips:
        logger.info("No clips found in %s, falling back to MINECRAFT_BG_PATH", gameplays_dir)
        return config.MINECRAFT_BG_PATH
    chosen = random.choice(clips)
    logger.info("Picked random gameplay background: %s (%d clips available)", chosen, len(clips))
    return str(chosen)


def _character_windows(timeline: list, character: str):
    return [(e["start"], e["end"]) for e in timeline if e["character"] == character]


def _enable_expr(windows):
    return "+".join(f"between(t,{s},{e})" for s, e in windows)


def _slide_x_expr(windows, direction, duration):
    """Slide-in x offset: off-screen at each window's start, eased to 0 over
    `duration` seconds. Windows never overlap for a single character, so at
    most one term is non-zero at any t - summing them is safe.
    """
    offset = -config.VIDEO_WIDTH if direction == "left" else config.VIDEO_WIDTH
    terms = []
    for s, e in windows:
        progress = f"clip((t-{s})/{duration},0,1)"
        slide = f"({offset}*(1-{progress}))"
        terms.append(f"if(between(t,{s},{e}),{slide},0)")
    return "+".join(terms) if terms else "0"


def render(timeline: list):
    duration = timeline[-1]["end"]
    characters = sorted({e["character"] for e in timeline})

    for char in characters:
        if char not in config.CHARACTER_PNGS:
            raise ValueError(f"No PNG configured for character '{char}' (check config.CHARACTER_PNGS)")

    inputs = ["-stream_loop", "-1", "-i", _pick_background()]

    png_input_index = {}
    idx = 1
    for char in characters:
        inputs += ["-loop", "1", "-t", str(duration), "-i", str(config.CHARACTER_PNGS[char])]
        png_input_index[char] = idx
        idx += 1
    audio_index = idx
    inputs += ["-i", str(config.FINAL_AUDIO_PATH)]
    idx += 1

    sfx_input_index = {}
    for char in characters:
        sfx_path = config.CHARACTER_SFX.get(char)
        if sfx_path:
            inputs += ["-i", str(sfx_path)]
            sfx_input_index[char] = idx
            idx += 1

    filters = [
        f"[0:v]scale={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT},setsar=1[bg]"
    ]
    for char in characters:
        i = png_input_index[char]
        filters.append(f"[{i}:v]scale={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT}[char{i}]")

    last_label = "bg"
    for n, char in enumerate(characters):
        i = png_input_index[char]
        windows = _character_windows(timeline, char)
        enable_expr = _enable_expr(windows)
        direction = config.CHARACTER_SLIDE_DIRECTION.get(char, "left")
        x_expr = _slide_x_expr(windows, direction, config.SLIDE_ANIMATION_DURATION)
        out_label = f"ov{n}"
        filters.append(
            f"[{last_label}][char{i}]overlay=x='{x_expr}':y=0:enable='{enable_expr}'[{out_label}]"
        )
        last_label = out_label

    captions_path = str(config.CAPTIONS_PATH.resolve()).replace("\\", "/").replace(":", "\\:")
    fonts_dir = str(Path(config.CAPTION_FONT_PATH).resolve().parent).replace("\\", "/").replace(":", "\\:")
    filters.append(f"[{last_label}]subtitles='{captions_path}':fontsdir='{fonts_dir}'[vout]")

    sfx_labels = []
    for char in characters:
        if char not in sfx_input_index:
            continue
        i = sfx_input_index[char]
        offset_s = config.CHARACTER_SFX_OFFSET_MS.get(char, 0) / 1000.0
        for n, (start, _end) in enumerate(_character_windows(timeline, char)):
            delay_ms = max(0, round((start + offset_s) * 1000))
            label = f"sfx{i}_{n}"
            filters.append(f"[{i}:a]adelay={delay_ms}|{delay_ms},volume={config.SFX_VOLUME}[{label}]")
            sfx_labels.append(label)

    if sfx_labels:
        amix_inputs = f"[{audio_index}:a]" + "".join(f"[{l}]" for l in sfx_labels)
        filters.append(f"{amix_inputs}amix=inputs={1 + len(sfx_labels)}:duration=first:normalize=0[aout]")
        audio_out = "[aout]"
    else:
        audio_out = f"{audio_index}:a"

    filter_complex = ";".join(filters)

    cmd = [
        config.FFMPEG_BIN, "-y",
        *inputs,
        "-t", str(duration),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", audio_out,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-shortest",
        str(config.RENDER_PATH),
    ]

    logger.info("Running ffmpeg render (duration=%.2fs)", duration)
    logger.debug("ffmpeg command: %s", " ".join(cmd))
    subprocess.run(cmd, check=True)
    logger.info("Render written: %s", config.RENDER_PATH)
