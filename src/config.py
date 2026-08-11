import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent

FISH_API_KEY = os.getenv("FISH_API_KEY", "")
FISH_MODEL = os.getenv("FISH_MODEL", "s2.1-pro-free")
PETER_VOICE_ID = os.getenv("PETER_VOICE_ID", "")
STEWIE_VOICE_ID = os.getenv("STEWIE_VOICE_ID", "")

VOICE_IDS = {
    "Peter Griffin": PETER_VOICE_ID,
    "Stewie Griffin": STEWIE_VOICE_ID,
}

MINECRAFT_BG_PATH = os.getenv("MINECRAFT_BG_PATH", "assets/minecraft_bg.mp4")
GAMEPLAYS_DIR = os.getenv("GAMEPLAYS_DIR", "assets/gameplays")
PETER_PNG_PATH = os.getenv("PETER_PNG_PATH", "assets/peter_full.png")
STEWIE_PNG_PATH = os.getenv("STEWIE_PNG_PATH", "assets/stewie_full.png")

CHARACTER_PNGS = {
    "Peter Griffin": PETER_PNG_PATH,
    "Stewie Griffin": STEWIE_PNG_PATH,
}

CHARACTER_SLIDE_DIRECTION = {
    "Peter Griffin": "left",
    "Stewie Griffin": "right",
}
SLIDE_ANIMATION_DURATION = float(os.getenv("SLIDE_ANIMATION_DURATION", "0.2"))

SFX_PETER_PATH = os.getenv("SFX_PETER_PATH", "")
SFX_STEWIE_PATH = os.getenv("SFX_STEWIE_PATH", "")
CHARACTER_SFX = {
    "Peter Griffin": SFX_PETER_PATH,
    "Stewie Griffin": SFX_STEWIE_PATH,
}

SFX_VOLUME = float(os.getenv("SFX_VOLUME", "0.3"))

# Offset (ms) applied to each SFX's trigger time relative to its window start,
# to compensate for how far the clip's audible "hit" sits from its file start
# (e.g. woosh.mp3's perceptual onset lands later in the file than swish.mp3's,
# so it fires earlier to land at the same moment).
SFX_PETER_OFFSET_MS = int(os.getenv("SFX_PETER_OFFSET_MS", "0"))
SFX_STEWIE_OFFSET_MS = int(os.getenv("SFX_STEWIE_OFFSET_MS", "0"))
CHARACTER_SFX_OFFSET_MS = {
    "Peter Griffin": SFX_PETER_OFFSET_MS,
    "Stewie Griffin": SFX_STEWIE_OFFSET_MS,
}

CAPTION_FONT_PATH = os.getenv("CAPTION_FONT_PATH", "assets/caption_font.ttf")
CAPTION_FONT_SIZE = int(os.getenv("CAPTION_FONT_SIZE", "64"))
CAPTION_TEXT_COLOR = os.getenv("CAPTION_TEXT_COLOR", "&H00FFFFFF")
CAPTION_HIGHLIGHT_COLOR = os.getenv("CAPTION_HIGHLIGHT_COLOR", "&H0000D7FF")
CAPTION_Y_OFFSET = int(os.getenv("CAPTION_Y_OFFSET", "12"))
CAPTION_OUTLINE = int(os.getenv("CAPTION_OUTLINE", "3"))
CAPTION_SHADOW = int(os.getenv("CAPTION_SHADOW", "0"))
CAPTION_LETTER_SPACING = int(os.getenv("CAPTION_LETTER_SPACING", "0"))
CAPTION_WORDS_PER_CHUNK = int(os.getenv("CAPTION_WORDS_PER_CHUNK", "4"))

VIDEO_WIDTH = int(os.getenv("VIDEO_WIDTH", "1080"))
VIDEO_HEIGHT = int(os.getenv("VIDEO_HEIGHT", "1920"))

LINE_GAP_MS = int(os.getenv("LINE_GAP_MS", "300"))
AUDIO_SPEED_FACTOR = float(os.getenv("AUDIO_SPEED_FACTOR", "1.0"))
NORMALIZE_SPEECH = os.getenv("NORMALIZE_SPEECH", "true").lower() in ("true", "1", "yes")
SPEECH_GAIN_DB = float(os.getenv("SPEECH_GAIN_DB", "0.0"))
PETER_GAIN_DB = float(os.getenv("PETER_GAIN_DB", "0.0"))
STEWIE_GAIN_DB = float(os.getenv("STEWIE_GAIN_DB", "0.0"))
CHARACTER_GAIN_DB = {
    "Peter Griffin": PETER_GAIN_DB,
    "Stewie Griffin": STEWIE_GAIN_DB,
}

WORK_MAX_AGE_DAYS = float(os.getenv("WORK_MAX_AGE_DAYS", "2"))

OUTPUT_MAX_AGE_DAYS = float(os.getenv("OUTPUT_MAX_AGE_DAYS", "15"))

FFMPEG_BIN = os.getenv("FFMPEG_BIN", "ffmpeg")
FFPROBE_BIN = os.getenv(
    "FFPROBE_BIN",
    str(Path(FFMPEG_BIN).with_name("ffprobe.exe")) if FFMPEG_BIN != "ffmpeg" else "ffprobe",
)

if FFMPEG_BIN != "ffmpeg":
    # pydub's get_prober_name() does a PATH lookup for the literal name
    # "ffprobe" and ignores AudioSegment.ffprobe, so a custom install location
    # only works if it's actually on PATH for this process.
    _bin_dir = str(Path(FFMPEG_BIN).parent)
    if _bin_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = _bin_dir + os.pathsep + os.environ.get("PATH", "")

from pydub import AudioSegment as _AudioSegment  # noqa: E402

_AudioSegment.converter = FFMPEG_BIN
_AudioSegment.ffprobe = FFPROBE_BIN

# Disposable per-run intermediates (per-line audio, timeline, captions, the
# raw render). Cleared before each new script - never holds finished videos.
WORK_DIR = PROJECT_ROOT / "work"
AUDIO_DIR = WORK_DIR / "audio"
FINAL_AUDIO_PATH = WORK_DIR / "final_audio.mp3"
TIMELINE_PATH = WORK_DIR / "timeline.json"
WORDS_PATH = WORK_DIR / "words.json"
CAPTIONS_PATH = WORK_DIR / "captions.ass"
RENDER_PATH = WORK_DIR / "render.mp4"

# Only ever holds finished, descriptively-named videos - nothing disposable.
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

AUDIO_DIR.mkdir(parents=True, exist_ok=True)
