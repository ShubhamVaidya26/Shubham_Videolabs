import logging
from pathlib import Path

import config

logger = logging.getLogger(__name__)

ASS_HEADER_TEMPLATE = """[Script Info]
Title: Auto-generated Captions
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.601

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,{font},{size},{text_color},{text_color},&H00000000,&H00000000,-1,0,0,0,100,100,{spacing},0,1,{outline},{shadow},5,20,20,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _fmt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"


def _font_name(font_path: str) -> str:
    """Read the font's real internal family name (nameID 1).

    libass matches fonts in fontsdir by family name, not filename, so a
    filename that doesn't happen to match the font's actual family (e.g.
    "Marquee W00 Solid.ttf" vs the font's real family "MarqueeW00-Solid")
    silently falls back to a substitute font instead of erroring.
    """
    try:
        from fontTools.ttLib import TTFont

        family = TTFont(font_path, lazy=True)["name"].getDebugName(1)
        if family:
            return family
    except Exception as e:
        logger.warning("Could not read font family from %s (%s); using filename", font_path, e)
    return Path(font_path).stem


def _chunks(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def build(timeline: list, words: list):
    header = ASS_HEADER_TEMPLATE.format(
        width=config.VIDEO_WIDTH,
        height=config.VIDEO_HEIGHT,
        font=_font_name(config.CAPTION_FONT_PATH),
        size=config.CAPTION_FONT_SIZE,
        text_color=config.CAPTION_TEXT_COLOR,
        outline=config.CAPTION_OUTLINE,
        shadow=config.CAPTION_SHADOW,
        spacing=config.CAPTION_LETTER_SPACING,
    )

    center_x = config.VIDEO_WIDTH // 2
    center_y = config.VIDEO_HEIGHT // 2 - config.CAPTION_Y_OFFSET
    pos_tag = f"{{\\an5\\pos({center_x},{center_y})}}"

    lines = []
    for i, entry in enumerate(timeline):
        line_words = [w for w in words if w["line_index"] == i]
        if not line_words:
            continue

        for chunk in _chunks(line_words, config.CAPTION_WORDS_PER_CHUNK):
            upper_words = [w["word"].upper() for w in chunk]

            # One dialogue event per word: same chunk text every time, but
            # only the currently-spoken word is wrapped in the highlight
            # color override, then reset back to the base text color -
            # everything else stays plain, unlike cumulative \k karaoke fill.
            for j, w in enumerate(chunk):
                start = w["start"]
                end = chunk[j + 1]["start"] if j + 1 < len(chunk) else w["end"]

                parts = []
                for k, token in enumerate(upper_words):
                    if k == j:
                        parts.append(
                            f"{{\\c{config.CAPTION_HIGHLIGHT_COLOR}&}}{token}{{\\c{config.CAPTION_TEXT_COLOR}&}}"
                        )
                    else:
                        parts.append(token)

                text = pos_tag + " ".join(parts)
                lines.append(
                    f"Dialogue: 0,{_fmt_time(start)},{_fmt_time(end)},Karaoke,,0,0,0,,{text}"
                )

    config.CAPTIONS_PATH.write_text(header + "\n".join(lines) + "\n")
    logger.info("Captions written: %s (%d word-highlight events)", config.CAPTIONS_PATH, len(lines))
