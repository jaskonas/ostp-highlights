"""Web images: photo copies (a small square for the histogram, a large copy for the page) and a
link-preview image for every highlight."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

from .model import Edition, Highlight
from .share_image import share_image

SQUARE_PX = 64        # 2x the 28px square (and the hover card's thumbnail)
FULL_MAX_PX = 1400    # 2x the ~700px photo column
JPEG_QUALITY = 85


def make_images(edition: Edition, highlights: list[Highlight], out_dir: Path) -> None:
    sq_dir, full_dir, share_dir = out_dir / "img" / "sq", out_dir / "img" / "full", out_dir / "img" / "share"
    for d in (sq_dir, full_dir, share_dir):
        d.mkdir(parents=True, exist_ok=True)
    chapters = {c.name: c for c in edition.chapters}
    for h in highlights:
        share_image(edition, h, chapters[h.chapter]).save(
            share_dir / f"{h.slug}.jpg", quality=88, optimize=True, progressive=True)
        if h.photo is None:
            continue
        with Image.open(edition.root / h.photo.file) as src:
            img = ImageOps.exif_transpose(src).convert("RGB")
        ImageOps.fit(img, (SQUARE_PX, SQUARE_PX), Image.Resampling.LANCZOS).save(
            sq_dir / f"{h.slug}.jpg", quality=JPEG_QUALITY, optimize=True)
        full = img.copy()
        full.thumbnail((FULL_MAX_PX, FULL_MAX_PX), Image.Resampling.LANCZOS)  # never upscales
        full.save(full_dir / f"{h.slug}.jpg", quality=JPEG_QUALITY, optimize=True, progressive=True)
