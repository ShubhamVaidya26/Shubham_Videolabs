# AGENTS.md

Instructions for any agent (Claude Code or otherwise) working in this repo.

## First-time setup

Before running the pipeline in a repo/environment you haven't worked in before, verify:

1. **Dependencies installed**: `pip install -r requirements.txt`.
2. **ffmpeg reachable**: check `FFMPEG_BIN` in `.env` — if it's not `ffmpeg` (i.e. a full
   path), ffmpeg was installed but isn't on this process's PATH yet. Don't assume a bare
   `ffmpeg` on PATH works; verify with `ffmpeg -version` (or the `FFMPEG_BIN` path
   directly) before running anything.
3. **`.env` filled in**: `FISH_API_KEY`, `PETER_VOICE_ID`, `STEWIE_VOICE_ID` must be
   non-empty. Every other `.env` variable already has a working default and an inline
   comment explaining what it does — don't add new variables without a comment, and
   don't restructure/reorder existing ones without being asked.
4. **Assets present**: `assets/peter_full.png`, `assets/stewie_full.png`, at least one
   clip in `assets/gameplays/` (or a valid `MINECRAFT_BG_PATH` fallback), a font in
   `assets/font/`, and SFX files if `SFX_PETER_PATH`/`SFX_STEWIE_PATH` are set. If
   something's missing, ask the user for it rather than substituting a placeholder
   silently — asset choices (art, font, SFX) are deliberate creative decisions.
5. Do **not** fill in secrets (API keys) on the user's behalf or ask them to paste one
   into chat — have them edit `.env` directly.

Full setup walkthrough with more detail: `USER_MANUAL.md` §1.

## Turning a script into a video

1. Run `python src/main.py --script <path-to-script.json>`.
2. Intermediates (per-line audio, `timeline.json`, `words.json`, `captions.ass`, the raw render) are written to `work/` — never to `output/`. The pipeline logs `Render ready at work/render.mp4` when done.
3. Read the script's dialogue and come up with a short, descriptive kebab-case filename that captures the topic (e.g. `linux-vs-windows.mp4`). Don't ask the user for a name — pick one yourself.
4. Move the render into `output/` under that name:
   ```
   mv work/render.mp4 "output/<your-chosen-name>.mp4"
   ```
5. `output/` must only ever contain finished, named videos. Never leave `work/render.mp4`, debug frames, or other intermediates there.

## Workspace caching

`work/` is disposable and keyed to the *last* script processed via a content hash (`work/.script_hash`). `main.py` automatically wipes `work/` whenever the script content changes, so per-line audio from a previous script is never silently reused for a different one. Resuming a failed run of the *same* script (e.g. after a Fish Audio API error) is still cheap — just rerun the same `--script` path and already-generated lines are skipped.

Don't manually preserve or reuse `work/` across different scripts — let `main.py` manage it.

## Multiple gameplay backgrounds

`assets/gameplays/` holds a pool of background clips; `render_video.py` picks one at random per render. Drop new clips in there directly — no config changes needed.

## Key settings

All tunable behavior (fonts, caption styling, slide-in timing, SFX, voice IDs, etc.) lives in `.env`, loaded via `src/config.py`. Prefer adding a new `.env` variable over hardcoding a value when a setting is remotely likely to need tuning again.
