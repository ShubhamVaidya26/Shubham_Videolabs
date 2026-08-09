# Peter & Stewie Auto-Video Generator — Implementation Plan (v2: Full Automation)

## 1. Goal

Script JSON in → fully finished, postable Reel/Short out. Zero manual editing.

The agent takes:
- `script.json` — the dialogue
- Two **already-composited, fullscreen, pre-positioned** character PNGs (`peter_full.png`, `stewie_full.png`) — transparent everywhere except the character art, sized to the final video frame (e.g. 1080x1920)
- Your muted Minecraft gameplay video (any length — will be looped/trimmed to match dialogue length)
- A font file for captions
- Voice IDs (`.env`)

...and outputs one finished `.mp4`: Minecraft gameplay background → correct character full-frame overlay switching per line → word-by-word "railed" karaoke captions centered, positioned a fixed offset above center → fully synced audio.

This supersedes the v1 plan (black background, manually positioned PNGs, no captions) — v1 was a stepping stone; this is the real target.

---

## 2. What changed from v1, and why it matters technically

| v1 | v2 |
|---|---|
| Black background | Minecraft gameplay, muted, looped/trimmed to duration |
| Peter/Stewie as separate small PNGs, positioned in code | Two **fullscreen** pre-composited PNGs, just toggled on/off — no positioning logic needed at all |
| No captions | Word-level karaoke captions, centered, custom font |
| Fish Audio plain `/v1/tts` endpoint | Fish Audio `/v1/tts/stream/with-timestamp` endpoint — needed because railed/karaoke captions require **word-level timestamps**, which only the streaming-with-timestamp endpoint provides |

The single biggest technical addition here is getting word-level timing per line from Fish Audio, then turning that into a proper karaoke subtitle file. Everything else is a simplification compared to v1 (no manual positioning, no manual background trimming decisions).

---

## 3. Tech stack (unchanged core, one addition)

| Piece | Choice |
|---|---|
| Language | Python 3.10+ |
| TTS | Fish Audio `/v1/tts/stream/with-timestamp` (SSE) |
| Audio | `pydub` / `ffprobe` for durations, concatenation |
| Video | `ffmpeg` via `subprocess` |
| Captions | Generate an `.ass` (Advanced SubStation Alpha) subtitle file with karaoke (`\k`) tags, burned in via ffmpeg's `subtitles` filter — this is the standard, reliable way to get word-by-word highlight captions with a custom font and precise position, rather than hand-rolling per-word `drawtext` filters |

---

## 4. Project structure

```
project/
├── .env
├── script.json
├── assets/
│   ├── minecraft_bg.mp4        # any length, will be muted + looped/trimmed
│   ├── peter_full.png          # fullscreen, pre-positioned, transparent bg
│   ├── stewie_full.png         # fullscreen, pre-positioned, transparent bg
│   └── caption_font.ttf
├── output/
│   ├── audio/                  # per-line audio + per-line word timestamps
│   ├── final_audio.mp3
│   ├── timeline.json           # line-level: who's on screen when
│   ├── words.json              # word-level: for captions
│   ├── captions.ass
│   └── final_video.mp4
├── src/
│   ├── config.py
│   ├── generate_audio.py
│   ├── build_timeline.py
│   ├── generate_captions.py    # new
│   ├── render_video.py
│   └── main.py
└── requirements.txt
```

---

## 5. `.env`

```
FISH_API_KEY=your_key_here
PETER_VOICE_ID=xxxxxxxx
STEWIE_VOICE_ID=xxxxxxxx

MINECRAFT_BG_PATH=assets/minecraft_bg.mp4
PETER_PNG_PATH=assets/peter_full.png
STEWIE_PNG_PATH=assets/stewie_full.png

CAPTION_FONT_PATH=assets/caption_font.ttf
CAPTION_FONT_SIZE=64
CAPTION_TEXT_COLOR=&H00FFFFFF        # white, ASS hex format
CAPTION_HIGHLIGHT_COLOR=&H0000D7FF   # e.g. gold, ASS hex format
CAPTION_Y_OFFSET=12                  # pixels above exact vertical center
```

---

## 6. Module-by-module plan

### 6.1 `generate_audio.py`

For each line in `script.json`:
1. Look up voice ID by character.
2. Call:
   ```
   POST https://api.fish.audio/v1/tts/stream/with-timestamp
   Headers:
     Authorization: Bearer {FISH_API_KEY}
     Content-Type: application/json
     model: s2.1-pro
   Body:
     {
       "text": "<sentence>",
       "reference_id": "<voice id>",
       "format": "mp3"
     }
   ```
3. This is a Server-Sent Events stream. Consume it and separate two things as they arrive:
   - Audio chunks → concatenate → save as `output/audio/line_00.mp3`
   - Timestamp alignment snapshots → save as `output/audio/line_00_words.json`, e.g.:
     ```json
     [
       {"word": "Uploading", "start": 0.00, "end": 0.42},
       {"word": "PDFs", "start": 0.44, "end": 0.71},
       ...
     ]
     ```
     (times are local to that line, starting at 0)
4. Cache per-line outputs so a failed run can resume without re-calling already-completed lines.

**Contingency:** if in testing the timestamp granularity/accuracy from this endpoint isn't clean enough for good karaoke sync, fallback plan is to run each generated line's audio through a word-level forced aligner (e.g. Whisper with word timestamps) as a second pass — same downstream format, just a different source for `words.json`.

### 6.2 `build_timeline.py`

1. Concatenate all `line_XX.mp3` files in order with a fixed silence gap (default 300ms) → `final_audio.mp3`.
2. Build `timeline.json` (line-level — drives which character PNG is visible):
   ```json
   [
     {"character": "Peter Griffin", "start": 0.0, "end": 2.1},
     {"character": "Stewie Griffin", "start": 2.4, "end": 5.8}
   ]
   ```
3. Build `words.json` (word-level, globally offset — drives captions):
   - Take each line's local `_words.json`, shift every timestamp by that line's global start offset, tag each word with its character.
   - Concatenate into one flat list, in order, across the whole script.

### 6.3 `generate_captions.py` (new)

**Responsibility:** turn `words.json` into a `.ass` subtitle file with karaoke timing, ready to burn in.

1. Group words back into their original lines (using line boundaries from `timeline.json`) so each caption "card" on screen is one full line of dialogue, not one word at a time floating alone — standard karaoke-caption UX is: show the whole line, highlight the active word as it's spoken.
2. For each line, build one ASS dialogue event spanning that line's start→end, using `\k` karaoke tags per word with each word's duration (in centiseconds, as ASS requires) to drive the highlight timing.
3. Style block: your provided font (`CAPTION_FONT_PATH`), size, primary color = unhighlighted text color, secondary color = highlight color, alignment = centered, `MarginV` calculated to land the caption block at `CAPTION_Y_OFFSET` px above exact vertical center of the frame.
4. Write `output/captions.ass`.

### 6.4 `render_video.py`

1. Total duration = last entry in `timeline.json`.
2. Prep Minecraft background: mute it (`-an` on that input) and loop/trim to exactly match duration (`-stream_loop -1 -t {duration}` if shorter than needed, `-t {duration}` if longer), scaled/cropped to 1080x1920.
3. Overlay chain: for each `timeline.json` entry, overlay the matching **fullscreen** character PNG with `enable='between(t,{start},{end})'` — no x/y positioning needed since the PNGs are already fullscreen and pre-positioned, this is a pure visibility toggle.
4. Burn in captions: apply `-vf "...,subtitles=output/captions.ass:fontsdir=assets"` (`fontsdir` lets ffmpeg use your custom font file directly without installing it system-wide).
5. Mux `final_audio.mp3`.
6. Export `output/final_video.mp4` — H.264, yuv420p, aac, 1080x1920, Reels-ready.

### 6.5 `main.py`

```
python src/main.py --script script.json
```
Runs all four steps in order, logs progress, and skips any step whose cached output already exists (so re-runs after a mid-pipeline failure are cheap).

---

## 7. Assets checklist (what you need to have ready)

- `peter_full.png` / `stewie_full.png` — fullscreen (match final video resolution), transparent background, characters already positioned exactly where you want them on screen
- Minecraft gameplay clip — any length, will be auto-muted and looped/trimmed, so one long clip can be reused across many videos
- A `.ttf`/`.otf` font file for captions
- Voice IDs for both characters

## 8. Edge cases

- Line's word timestamps missing/malformed from the API → fall back to evenly distributing the line's total duration across its words (rough but keeps the pipeline from breaking) and log a warning for that line.
- PNG resolution mismatch with target video resolution → auto-scale to fill frame on load, but flag it since it may distort pre-positioned art.
- Very long single lines → ASS captions will still show the full line with karaoke progression; no line-splitting logic needed unless you want multi-row captions for very long lines (can add later if it comes up).

## 9. Testing plan

1. Run one 2-line test script first — confirm word timestamps look sane and captions visually sync before running a full script.
2. Check caption position and font render exactly as expected against your real Minecraft footage.
3. Confirm character switch timing has no visible lag against the audio.
4. Only then run a full 6+ line real script end-to-end.

## 10. What I need from you to start building

- Confirm `.env` values / paths above
- Your two fullscreen character PNGs (or placeholders to build against first)
- A sample Minecraft clip
- Your caption font file
- Your preferred caption highlight color + exact `CAPTION_Y_OFFSET` (you said 10-15px above center — pick one, or I'll default to 12px)
