# User Manual — Peter & Stewie Auto-Video Generator

Turns a script of Peter/Stewie dialogue into a finished, captioned, Reels/Shorts-ready
`.mp4`: Minecraft (or any) gameplay background, character art that slides in with sound
effects as each one speaks, and word-by-word karaoke captions - fully automated from a
JSON script to a finished video.

---

## 1. One-time setup

### 1.1 Install dependencies

```
pip install -r requirements.txt
```

You also need **ffmpeg** installed and reachable (see `FFMPEG_BIN` in `.env` if it's not
on your system PATH).

### 1.2 Fill in `.env`

`.env` already has every setting the pipeline reads, each with an explanatory comment
above it. You shouldn't need to touch most of them — just make sure these are filled in
before your first run:

- `FISH_API_KEY`, `PETER_VOICE_ID`, `STEWIE_VOICE_ID` — your Fish Audio credentials
- `FFMPEG_BIN` — path to your ffmpeg install, if it's not on PATH

Everything else (captions, video size, animation timing, SFX, cleanup ages) has a
working default already set. See §4 below for what each one does.

### 1.3 Add your assets

| What | Where | Notes |
|---|---|---|
| Peter artwork | `assets/peter_full.png` (path set by `PETER_PNG_PATH`) | Fullscreen (matches `VIDEO_WIDTH`x`VIDEO_HEIGHT`), transparent background, character already positioned exactly where you want it on screen. The pipeline only ever toggles it on/off — it never repositions or resizes the art itself beyond a straight scale-to-fit. |
| Stewie artwork | `assets/stewie_full.png` (path set by `STEWIE_PNG_PATH`) | Same requirements as above. |
| Gameplay clips | `assets/gameplays/` (folder set by `GAMEPLAYS_DIR`) | Drop in as many `.mp4`/`.mov`/`.mkv`/`.webm`/`.avi` clips as you want. **One is picked at random for every render** — no config change needed to add more variety. Clips are automatically muted and looped/trimmed to match the dialogue length, so any length works. If this folder is empty, the pipeline falls back to the single clip at `MINECRAFT_BG_PATH`. |
| Caption font | `assets/font/` (path set by `CAPTION_FONT_PATH`) | Any `.ttf`/`.otf`. The pipeline reads the font's real internal family name from the file itself (not the filename) to select it correctly in the rendered captions. |
| Entry sound effects | `assets/sfx/` (paths set by `SFX_PETER_PATH` / `SFX_STEWIE_PATH`) | Short clips played each time a character slides into view. If you swap in new SFX files and the "hit" doesn't feel synced to the animation, see §5.3. |

None of the above need code changes — everything is just a file path in `.env`.

---

## 2. Writing a script

A script is a JSON file with a `dialogue` list. Each entry needs a `character` (must be
exactly `"Peter Griffin"` or `"Stewie Griffin"`) and a line of dialogue, under either
`sentence` or `text`:

```json
{
  "dialogue": [
    { "character": "Peter Griffin", "sentence": "Stewie, check this out." },
    { "character": "Stewie Griffin", "sentence": "What is it now, you buffoon?" }
  ]
}
```

A bare list of `{"character": ..., "text": ...}` objects (no `dialogue` wrapper) also
works — `main.py` accepts both shapes.

Save it anywhere (e.g. `script.json`, `my_new_video.json`) — the filename doesn't matter,
just point `--script` at it when you run the pipeline.

---

## 3. Running the pipeline

```
python src/main.py --script path/to/your_script.json
```

This runs four steps in order, logging progress as it goes:

1. **Audio generation** — calls Fish Audio per line for speech + word-level timestamps.
2. **Timeline building** — concatenates all lines into one audio track with gaps
   (`LINE_GAP_MS`) between them, and builds the character-switch/caption timing data.
3. **Caption generation** — builds the `.ass` karaoke caption file.
4. **Video render** — ffmpeg composites background + character overlays + captions + SFX
   + audio into one file.

### Where things go

- **`work/`** — everything the pipeline generates along the way (per-line audio, the
  concatenated track, timeline/word timing JSON, the caption file, and the raw render)
  lands here. It's disposable scratch space, not a deliverable.
- **`output/`** — only ever holds **finished, descriptively-named videos**. The pipeline
  itself does *not* put anything here automatically — see §3.1.

### 3.1 Naming and publishing the finished video

When step 4 finishes, the pipeline logs:

```
Render ready at work/render.mp4 - name it by analyzing the script and move it into output/
```

It deliberately stops there instead of guessing a filename. If you're working with an
AI agent (Claude Code, etc.) to run this pipeline, it should read the script's dialogue,
come up with a short topic-based name (e.g. `linux-vs-windows.mp4`, not
`final_video.mp4` or a name with the character names in it), and move the file itself:

```
mv work/render.mp4 "output/your-chosen-name.mp4"
```

If you're running the pipeline yourself without an agent, just rename and move
`work/render.mp4` into `output/` by hand once you're happy with it.

### 3.2 Re-running the same script

If a run fails partway (e.g. an API error), just run the exact same command again —
`work/` caches each completed step, so already-generated lines/audio/captions aren't
regenerated and you don't burn extra API calls.

### 3.3 Switching to a different script

Nothing to clean up manually. `main.py` hashes the script's content on every run — if it
doesn't match the hash of whatever's currently cached in `work/`, the whole `work/`
directory is wiped automatically before processing starts. This prevents a subtle bug
class where a new script's line 1 could otherwise silently reuse a previous script's
line 1 audio (they're cached by position, not content).

### 3.4 Automatic cleanup

Every time you run the pipeline, it also purges old files:

- anything in `work/` older than `WORK_MAX_AGE_DAYS` (default 2 days)
- anything in `output/` older than `OUTPUT_MAX_AGE_DAYS` (default 15 days)

This only runs when the pipeline is invoked — it's not a background/scheduled job. If
you go many days without generating a video, stale files won't be purged until your next
run.

---

## 4. Project structure

```
.
├── .env                     # all tunable settings (see §1.2 / §4 and the file's own comments)
├── AGENTS.md                # workflow rules for AI agents working in this repo
├── USER_MANUAL.md           # this file
├── requirements.txt
├── assets/
│   ├── peter_full.png       # fullscreen Peter art
│   ├── stewie_full.png      # fullscreen Stewie art
│   ├── gameplays/           # pool of background clips (random pick per render)
│   ├── font/                # caption font file(s)
│   └── sfx/                 # entry sound effects
├── src/
│   ├── config.py             # loads .env, resolves all paths/settings
│   ├── cleanup.py            # age-based purge of work/ and output/
│   ├── generate_audio.py     # Fish Audio TTS + word-timestamp extraction, per line
│   ├── build_timeline.py     # concatenates audio, builds timeline.json + words.json
│   ├── generate_captions.py  # builds the karaoke .ass caption file
│   ├── render_video.py       # the ffmpeg composite: background + overlays + captions + SFX + audio
│   └── main.py                # orchestrates the four steps, entry point
├── work/                    # disposable per-run intermediates (see §3)
└── output/                  # finished, named videos only (see §3.1)
```

---

## 5. Tuning guide

Every setting below lives in `.env`, which already documents each one with an inline
comment — this section is the "why would I change this" companion to that.

### 5.1 Captions

- **Font/size/color/outline/shadow/letter-spacing** — straightforward visual tuning.
  After changing any of these, re-render and check the *longest* caption line in your
  script for overflow (a large font + many words-per-chunk can push text past the frame
  edges) — see the note on `CAPTION_WORDS_PER_CHUNK` below.
- **`CAPTION_WORDS_PER_CHUNK`** — controls how many words share one on-screen caption
  card. Fewer words per chunk means more frequent, shorter caption cards, which gives you
  more headroom to run a larger font size without the text overflowing the frame width.
  If you increase the font size and start seeing captions run edge-to-edge, lower this.
- **`CAPTION_Y_OFFSET`** — positive values move captions up from exact vertical center.

### 5.2 Character animation

- **`SLIDE_ANIMATION_DURATION`** — how long the slide-in takes. Peter always enters from
  the left, Stewie from the right (hardcoded in `config.CHARACTER_SLIDE_DIRECTION`, since
  this project is specifically Peter/Stewie — not exposed via `.env`).

### 5.3 Entry SFX and syncing a new sound to the animation

If you swap in new SFX files and they feel out of sync with the slide-in, it's usually
because the clip's audible "hit" doesn't sit at the very start of the file (e.g. a bit of
lead-in silence or ramp-up before the actual whoosh). Use `SFX_PETER_OFFSET_MS` /
`SFX_STEWIE_OFFSET_MS` to compensate: a negative value fires the clip that many
milliseconds *before* the slide-in starts, so its perceptual peak lands on the animation
instead of the file's literal start. Finding the right value means listening for where a
clip's actual "hit" lands relative to its own start and offsetting to compensate — get in
touch with whoever set this up (or measure it — see `SFX_STEWIE_OFFSET_MS`'s comment in
`.env` for the reasoning) if a new pair of SFX needs recalibrating.

### 5.4 Video output

- **`VIDEO_WIDTH` / `VIDEO_HEIGHT`** — output resolution. 1080x1920 (vertical 9:16) is
  what Reels/Shorts expect; changing this also changes where captions/overlays are sized
  and positioned since everything is computed relative to these values.
- **`LINE_GAP_MS`** — pacing between dialogue lines. Higher feels slower/more deliberate,
  lower feels snappier.

### 5.5 Cleanup ages

`WORK_MAX_AGE_DAYS` / `OUTPUT_MAX_AGE_DAYS` — see §3.4. Raise `OUTPUT_MAX_AGE_DAYS` if
you want to keep published videos around longer before they're auto-deleted.

---

## 6. Troubleshooting

- **`402 Payment Required` from Fish Audio** — your API key/model combo doesn't have
  quota. Confirm `FISH_MODEL` (set in `src/config.py`, defaults to the free
  `s2.1-pro-free` tier) matches a plan your key actually has access to.
- **ffmpeg not found** — set `FFMPEG_BIN` to the full path of `ffmpeg.exe` rather than
  relying on PATH, especially right after installing ffmpeg (a fresh shell/process is
  needed to pick up a PATH change, and this project's pydub calls need it too).
- **Captions overflow the frame edges** — lower `CAPTION_WORDS_PER_CHUNK` and/or
  `CAPTION_FONT_SIZE`. Check your script's single longest line specifically, since that's
  always the worst case.
- **A new SFX feels out of sync** — see §5.3.
- **Two different scripts seem to have mixed-up audio** — shouldn't happen; `main.py`
  auto-wipes `work/` on script-content changes (§3.3). If you ever manually copied files
  into `work/` outside the pipeline, that protection doesn't apply — let the pipeline
  manage `work/` itself rather than hand-editing its contents.
