"""The 1200×630 link-preview image for one highlight, in the site's brand.

Left: the highlight's square, enlarged: the chapter's color and pattern at 0.8 over vellum (or
over the photo, as on the site), with the Top Ten number in its corner. Right: the chapter, the
title sized to fit, and a footer with the wordmark and the edition's name.
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .model import REPO_ROOT, Chapter, Edition, Highlight

SHARE_SIZE = (1200, 630)
TITLE_WIDTH = 596                 # px: the text column runs from x=540 to x=1136
TITLE_HEIGHT = 320                # px: from y=150 to the footer
TITLE_SIZES = range(60, 35, -2)   # px: 60 down to 36
LINE_HEIGHT = 1.15

FONTS = REPO_ROOT / "static" / "fonts"
SERIF = FONTS / "source-serif-4-latin-600-normal.woff2"
SANS = FONTS / "public-sans-latin-600-normal.woff2"
DISPLAY = FONTS / "cinzel-latin-600-normal.woff2"

VELLUM, INK, SLATE = (250, 246, 236), (14, 26, 43), (75, 85, 104)
BRONZE, GOLD, NAVY = (140, 106, 30), (201, 165, 90), (31, 58, 96)
PRIMARY = {"red": (213, 43, 30), "yellow": (242, 194, 0), "blue": (31, 78, 159)}
ALPHA = round(0.8 * 255)

SQ, SQ_X, SQ_Y = 420, 64, 105     # the square: size and top-left corner
TEXT_X = 540


def _font(path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def _wrap(title: str, font: ImageFont.FreeTypeFont, width: int) -> list[str] | None:
    """Greedy word wrap; None if a single word is wider than the column."""
    lines: list[str] = []
    for word in title.split():
        if font.getlength(word) > width:
            return None
        if lines and font.getlength(f"{lines[-1]} {word}") <= width:
            lines[-1] = f"{lines[-1]} {word}"
        else:
            lines.append(word)
    return lines


def fit_title(title: str, width: int, max_lines: int = 5, max_height: int = TITLE_HEIGHT) -> tuple[int, list[str]]:
    """The largest size (60 down to 36) whose wrap fits the column; else 36 and its wrap."""
    for size in TITLE_SIZES:
        lines = _wrap(title, _font(SERIF, size), width)
        if lines and len(lines) <= max_lines and len(lines) * size * LINE_HEIGHT <= max_height:
            return size, lines
    smallest = TITLE_SIZES[-1]
    return smallest, _wrap(title, _font(SERIF, smallest), width) or [title]


def _pattern(color: str, pattern: str) -> Image.Image:
    """The chapter's color at 0.8 in its pattern, scaled up from the site's CSS."""
    layer = Image.new("RGBA", (SQ, SQ), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    fill = (*PRIMARY[color], ALPHA)
    if pattern == "solid":
        draw.rectangle((0, 0, SQ, SQ), fill=fill)
    elif pattern == "hatch":                       # 45° stripes, 18px on and 24px off
        step = round(42 * 2 ** 0.5)
        for x in range(-SQ, 2 * SQ, step):
            draw.line((x, 0, x + SQ, SQ), fill=fill, width=18)
    elif pattern == "dot":                         # dots of radius 15 on a 45px grid
        for cy in range(0, SQ + 45, 45):
            for cx in range(0, SQ + 45, 45):
                draw.ellipse((cx - 15, cy - 15, cx + 15, cy + 15), fill=fill)
    return layer


def _spaced(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font, fill, spacing: float) -> None:
    """Text with letter spacing, which Pillow lacks."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + spacing


def _arc(draw: ImageDraw.ImageDraw, x: int, y: int, width: int) -> None:
    """The gold arc under the wordmark, as in the site header (a quadratic curve)."""
    pts = []
    for i in range(41):
        t = i / 40
        px = (1 - t) ** 2 * 0 + 2 * (1 - t) * t * (width / 2) + t ** 2 * width
        py = (1 - t) ** 2 * 10 + 2 * (1 - t) * t * -10 + t ** 2 * 10
        pts.append((x + px, y + py))
    draw.line(pts, fill=GOLD, width=2)


def share_image(edition: Edition, h: Highlight, chapter: Chapter) -> Image.Image:
    img = Image.new("RGB", SHARE_SIZE, VELLUM)
    if h.photo is not None:
        with Image.open(edition.root / h.photo.file) as src:
            base = ImageOps.fit(ImageOps.exif_transpose(src).convert("RGB"), (SQ, SQ), Image.Resampling.LANCZOS)
    else:
        base = Image.new("RGB", (SQ, SQ), VELLUM)
    square = Image.alpha_composite(base.convert("RGBA"), _pattern(chapter.color, chapter.pattern)).convert("RGB")
    img.paste(square, (SQ_X, SQ_Y))
    draw = ImageDraw.Draw(img)
    draw.rectangle((SQ_X, SQ_Y, SQ_X + SQ - 1, SQ_Y + SQ - 1), outline=INK, width=3)
    if h.top_ten_rank:
        draw.rectangle((SQ_X, SQ_Y, SQ_X + 64, SQ_Y + 64), fill=INK)
        draw.text((SQ_X + 32, SQ_Y + 33), str(h.top_ten_rank), font=_font(SANS, 34), fill=VELLUM, anchor="mm")

    _spaced(draw, (TEXT_X, SQ_Y + 2), h.chapter.upper(), _font(SANS, 22), BRONZE, 3)
    size, lines = fit_title(h.title, TITLE_WIDTH)
    serif = _font(SERIF, size)
    y = 150
    for line in lines:
        draw.text((TEXT_X, y), line, font=serif, fill=INK)
        y += round(size * LINE_HEIGHT)

    _spaced(draw, (TEXT_X, 488), "OFFICE OF SCIENCE AND TECHNOLOGY POLICY", _font(DISPLAY, 20), NAVY, 1.4)
    _arc(draw, TEXT_X, 516, 330)
    _spaced(draw, (TEXT_X, 545), f"{edition.title.upper()} · {edition.year}", _font(SANS, 18), SLATE, 2.2)
    return img
