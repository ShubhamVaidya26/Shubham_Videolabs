import json
import logging

from pydub import AudioSegment

import config

logger = logging.getLogger(__name__)


def build(script: list):
    combined = AudioSegment.empty()
    silence = AudioSegment.silent(duration=config.LINE_GAP_MS)

    timeline = []
    all_words = []

    for i, line in enumerate(script):
        character = line["character"]
        audio_path = config.AUDIO_DIR / f"line_{i:02d}.mp3"
        words_path = config.AUDIO_DIR / f"line_{i:02d}_words.json"

        segment = AudioSegment.from_file(audio_path)
        line_words = json.loads(words_path.read_text())

        start = combined.duration_seconds
        combined += segment
        end = combined.duration_seconds

        timeline.append({"character": character, "start": round(start, 3), "end": round(end, 3)})

        for w in line_words:
            all_words.append({
                "word": w["word"],
                "start": round(start + w["start"], 3),
                "end": round(start + w["end"], 3),
                "character": character,
                "line_index": i,
            })

        if i < len(script) - 1:
            combined += silence

    combined.export(config.FINAL_AUDIO_PATH, format="mp3")
    config.TIMELINE_PATH.write_text(json.dumps(timeline, indent=2))
    config.WORDS_PATH.write_text(json.dumps(all_words, indent=2))

    logger.info("Timeline built: %d lines, %.2fs total", len(timeline), combined.duration_seconds)
    return timeline, all_words
