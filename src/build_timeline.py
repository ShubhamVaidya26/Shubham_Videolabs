import json
import logging
import os
import subprocess
import tempfile

from pydub import AudioSegment

import config

logger = logging.getLogger(__name__)


def _speedup_segment(segment: AudioSegment, speed: float) -> AudioSegment:
    if speed == 1.0:
        return segment
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f_in, \
         tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f_out:
        in_path = f_in.name
        out_path = f_out.name

    try:
        segment.export(in_path, format="mp3")
        cmd = [
            config.FFMPEG_BIN,
            "-y",
            "-i", in_path,
            "-filter:a", f"atempo={speed}",
            out_path
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return AudioSegment.from_file(out_path)
    finally:
        if os.path.exists(in_path):
            os.remove(in_path)
        if os.path.exists(out_path):
            os.remove(out_path)


def build(script: list):
    combined = AudioSegment.empty()
    silence = AudioSegment.silent(duration=config.LINE_GAP_MS) if config.LINE_GAP_MS > 0 else None
    speed = config.AUDIO_SPEED_FACTOR

    timeline = []
    all_words = []

    for i, line in enumerate(script):
        character = line["character"]
        audio_path = config.AUDIO_DIR / f"line_{i:02d}.mp3"
        words_path = config.AUDIO_DIR / f"line_{i:02d}_words.json"

        segment = AudioSegment.from_file(audio_path)
        if config.NORMALIZE_SPEECH:
            segment = segment.normalize()
        if config.SPEECH_GAIN_DB != 0.0:
            segment = segment + config.SPEECH_GAIN_DB
        
        char_gain = config.CHARACTER_GAIN_DB.get(character, 0.0)
        if char_gain != 0.0:
            segment = segment + char_gain
            
        line_words = json.loads(words_path.read_text())


        if speed != 1.0:
            segment = _speedup_segment(segment, speed)

        start = combined.duration_seconds
        combined += segment
        end = combined.duration_seconds

        timeline.append({"character": character, "start": round(start, 3), "end": round(end, 3)})

        for w in line_words:
            w_start = (w["start"] / speed) if speed != 1.0 else w["start"]
            w_end = (w["end"] / speed) if speed != 1.0 else w["end"]
            all_words.append({
                "word": w["word"],
                "start": round(start + w_start, 3),
                "end": round(start + w_end, 3),
                "character": character,
                "line_index": i,
            })

        if silence and i < len(script) - 1:
            combined += silence

    combined.export(config.FINAL_AUDIO_PATH, format="mp3")
    config.TIMELINE_PATH.write_text(json.dumps(timeline, indent=2))
    config.WORDS_PATH.write_text(json.dumps(all_words, indent=2))

    logger.info("Timeline built: %d lines, %.2fs total (speed=%.2fx, gap=%dms)", len(timeline), combined.duration_seconds, speed, config.LINE_GAP_MS)
    return timeline, all_words
