# DialogueLabs 🎬

DialogueLabs is an automated video generation pipeline designed to create high-quality, engaging short-form videos (e.g., TikToks, YouTube Shorts, Reels) from dialogue scripts. The pipeline integrates text-to-speech (TTS), character graphics, dynamic slide-in animations, custom sound effects, and karaoke-style burning-in captions over random gameplay backgrounds.

---

## Features

- **Text-to-Speech (TTS):** Integrates with [Fish Audio API](https://fish.audio/) to generate expressive character voices.
- **Dynamic Slide-in Animations:** Visual character overlays slide into place from the left/right when they speak.
- **Synchronized SFX:** Character-specific transition sound effects (e.g., wooshes) with customizable onset offsets.
- **Karaoke Captions:** Generates styled `.ass` captions with word-level highlight synchronization.
- **Gameplay Background Pool:** Automatically picks a gameplay clip at random from `assets/gameplays/` per render.
- **Smart Workspace Caching:** Workspace `work/` is keyed to the processed script content hash. Audio generation is skipped for identical runs, but cached files are cleared automatically if the script content changes.

---

## Prerequisites

1. **Python 3.10+**
2. **FFmpeg & FFprobe:** Installed and available on your system's `PATH`, or configured via environment variables.

---

## Setup & Installation

1. **Clone the repository** (or navigate to the workspace directory).
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure the environment:**
   Copy `.env` (or create one) and configure the variables:
   - `FISH_API_KEY`: Your Fish Audio API key.
   - `PETER_VOICE_ID` / `STEWIE_VOICE_ID`: Reference voice IDs for characters.
   - Check [.env](file:///c:/dialoguelabs/.env) for all available options including caption colors, fonts, slide duration, SFX volume, and ffmpeg paths.

---

## Directory Structure

- `src/` — Pipeline source code:
  - [main.py](file:///c:/dialoguelabs/src/main.py) — The main orchestrator.
  - [config.py](file:///c:/dialoguelabs/src/config.py) — Configuration and path resolution.
  - [generate_audio.py](file:///c:/dialoguelabs/src/generate_audio.py) — Calls Fish Audio API for speech and word timestamps.
  - [build_timeline.py](file:///c:/dialoguelabs/src/build_timeline.py) — Concatenates speech segments and compiles the timeline structure.
  - [generate_captions.py](file:///c:/dialoguelabs/src/generate_captions.py) — Builds the stylized `.ass` subtitle file.
  - [render_video.py](file:///c:/dialoguelabs/src/render_video.py) — Blends gameplay, character slide-ins, audio track, and captions using FFmpeg.
- `assets/` — Input resources:
  - `gameplays/` — Pool of background `.mp4` gameplay clips.
  - `font/` — TTF/OTF fonts for burned-in captions.
  - `sfx/` — Character transitions sound effects.
  - Character images (`peter_full.png`, `stewie_full.png`).
- `work/` — Temporary files / intermediate caches (audio files, timeline, captions, raw render).
- `output/` — Final, named videos.

---

## Usage

### 1. Prepare your script
Create or edit a script JSON file (e.g., `script.json`). It supports a list of dialogue items or a `"dialogue"` list key:
```json
[
  {"character": "Peter Griffin", "text": "Hey Stewie, check this out."},
  {"character": "Stewie Griffin", "text": "What is it now, you buffoon?"}
]
```

### 2. Run the pipeline
Execute the pipeline script:
```bash
python src/main.py --script script.json
```
The render progress will be displayed in the terminal.

### 3. Retrieve and name the video
1. When finished, the pipeline outputs a raw render file to `work/render.mp4`.
2. Inspect the script to come up with a short, descriptive kebab-case filename (e.g., `linux-vs-windows.mp4`).
3. Move the render into `output/` under that name:
   ```bash
   mv work/render.mp4 "output/linux-vs-windows.mp4"
   ```
   > [!IMPORTANT]
   > The `output/` directory must only ever contain finalized, named videos. Do not leave intermediates or `render.mp4` there.
