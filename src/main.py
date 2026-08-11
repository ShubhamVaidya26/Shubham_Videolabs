import argparse
import hashlib
import json
import logging
import shutil
from pathlib import Path

import config
import cleanup
import generate_audio
import build_timeline
import generate_captions
import render_video

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _ensure_clean_workspace(script_bytes: bytes):
    """Per-line caching in work/ only makes sense across retries of the SAME
    script (e.g. resuming after an API error) - across DIFFERENT scripts it
    silently reuses stale audio for lines at the same index. Wipe work/
    whenever the script content changes.
    """
    hash_marker = config.WORK_DIR / ".script_hash"
    digest = hashlib.sha256(script_bytes).hexdigest()
    if hash_marker.exists() and hash_marker.read_text().strip() == digest:
        config.AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        return
    if config.WORK_DIR.exists():
        logger.info("New/changed script detected, clearing work/ from previous run")
        shutil.rmtree(config.WORK_DIR)
    config.AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    hash_marker.write_text(digest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", default="script.json")
    args = parser.parse_args()

    cleanup.run()

    script_bytes = Path(args.script).read_bytes()
    raw = json.loads(script_bytes)
    raw_lines = raw["dialogue"] if isinstance(raw, dict) and "dialogue" in raw else raw
    script = [{"character": l["character"], "text": l.get("text", l.get("sentence"))} for l in raw_lines]

    _ensure_clean_workspace(script_bytes)

    logger.info("Step 1/4: generating audio + word timestamps per line")
    generate_audio.generate_all(script)

    logger.info("Step 2/4: building timeline + concatenated audio")
    if config.TIMELINE_PATH.exists() and config.WORDS_PATH.exists() and config.FINAL_AUDIO_PATH.exists():
        logger.info("Timeline cached, skipping")
        timeline = json.loads(config.TIMELINE_PATH.read_text())
        words = json.loads(config.WORDS_PATH.read_text())
    else:
        timeline, words = build_timeline.build(script)

    logger.info("Step 3/4: generating karaoke captions")
    if config.CAPTIONS_PATH.exists():
        logger.info("Captions cached, skipping")
    else:
        generate_captions.build(timeline, words)

    logger.info("Step 4/4: rendering video")
    if config.RENDER_PATH.exists():
        logger.info("Render already exists at %s, skipping", config.RENDER_PATH)
    else:
        render_video.render(timeline)

    logger.info(
        "Render ready at %s - name it by analyzing the script and move it into %s",
        config.RENDER_PATH, config.OUTPUT_DIR,
    )


if __name__ == "__main__":
    main()
