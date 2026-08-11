import base64
import json
import logging
from pathlib import Path

import requests

import config

logger = logging.getLogger(__name__)

FISH_TTS_URL = "https://api.fish.audio/v1/tts/stream/with-timestamp"


def _voice_id_for(character: str) -> str:
    voice_id = config.VOICE_IDS.get(character)
    if not voice_id:
        raise ValueError(
            f"No voice ID configured for character '{character}'. "
            f"Set PETER_VOICE_ID / STEWIE_VOICE_ID in .env, or add the character to config.VOICE_IDS."
        )
    return voice_id


def _parse_sse_stream(response, audio_path: Path):
    """Consume the SSE stream, splitting audio chunks from word-timestamp events.

    Each event carries an incremental `audio_base64` chunk to append, plus an
    `alignment.segments` list that is a cumulative snapshot of every word seen
    so far *within that chunk_seq* (not a new word per event) - so we keep only
    the latest snapshot per chunk_seq and offset its times by that chunk's
    `chunk_audio_offset_sec` once streaming ends, rather than appending per event.
    """
    audio_bytes = bytearray()
    latest_alignment_by_chunk = {}

    for raw_line in response.iter_lines(decode_unicode=True):
        if not raw_line or not raw_line.startswith("data:"):
            continue
        payload = raw_line[len("data:"):].strip()
        if not payload or payload == "[DONE]":
            continue
        try:
            event = json.loads(payload)
        except json.JSONDecodeError:
            logger.warning("Skipping unparsable SSE event: %s", payload[:200])
            continue

        audio_b64 = event.get("audio_base64")
        if audio_b64:
            audio_bytes.extend(base64.b64decode(audio_b64))

        alignment = event.get("alignment")
        segments = alignment.get("segments") if alignment else None
        if segments:
            chunk_seq = event.get("chunk_seq", 0)
            offset = event.get("chunk_audio_offset_sec", 0.0)
            latest_alignment_by_chunk[chunk_seq] = (offset, segments)

        if not audio_b64 and not segments:
            logger.debug("Unrecognized SSE event shape: %s", list(event.keys()))

    words = []
    for chunk_seq in sorted(latest_alignment_by_chunk):
        offset, segments = latest_alignment_by_chunk[chunk_seq]
        for seg in segments:
            words.append({
                "word": seg["text"],
                "start": round(offset + seg["start"], 3),
                "end": round(offset + seg["end"], 3),
            })

    audio_path.write_bytes(audio_bytes)
    return words


def _even_split_fallback(audio_path: Path, text: str):
    from pydub import AudioSegment

    audio = AudioSegment.from_file(audio_path)
    duration = len(audio) / 1000.0
    tokens = text.split()
    if not tokens:
        return []
    per_word = duration / len(tokens)
    words = []
    for i, token in enumerate(tokens):
        start = i * per_word
        end = start + per_word
        words.append({"word": token, "start": round(start, 3), "end": round(end, 3)})
    return words


def generate_line_audio(index: int, character: str, text: str) -> Path:
    audio_path = config.AUDIO_DIR / f"line_{index:02d}.mp3"
    words_path = config.AUDIO_DIR / f"line_{index:02d}_words.json"

    if audio_path.exists() and words_path.exists():
        logger.info("Line %02d cached, skipping", index)
        return audio_path

    voice_id = _voice_id_for(character)
    headers = {
        "Authorization": f"Bearer {config.FISH_API_KEY}",
        "Content-Type": "application/json",
        "model": config.FISH_MODEL,
    }
    body = {"text": text, "reference_id": voice_id, "format": "mp3"}

    logger.info("Generating audio for line %02d (%s): %s", index, character, text)
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            with requests.post(FISH_TTS_URL, headers=headers, json=body, stream=True, timeout=120) as response:
                response.raise_for_status()
                words = _parse_sse_stream(response, audio_path)
            break
        except Exception as e:
            if attempt < max_retries:
                logger.warning("Attempt %d/%d failed for line %02d: %s. Retrying in %ds...", attempt, max_retries, index, e, attempt * 5)
                import time
                time.sleep(attempt * 5)
            else:
                raise

    if not words:
        logger.warning("Line %02d: no word timestamps returned, falling back to even split", index)
        words = _even_split_fallback(audio_path, text)

    words_path.write_text(json.dumps(words, indent=2))
    return audio_path


def generate_all(script: list) -> list:
    results = []
    for i, line in enumerate(script):
        character = line["character"]
        text = line["text"]
        audio_path = generate_line_audio(i, character, text)
        results.append({"index": i, "character": character, "text": text, "audio_path": str(audio_path)})
    return results
