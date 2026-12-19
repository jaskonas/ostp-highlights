"""Web copies of highlight photos: a small square for the histogram and a large copy for the page."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

from .model import Edition, Highlight

SQUARE_PX = 64        # 2x the 28px square (and the hover card's thumbnail)
FULL_MAX_PX = 1400    # 2x the ~700px photo column
JPEG_QUALITY = 85


def make_images(edition: Edition, highlights: list[Highlight], out_dir: Path) -> None:
    sq_dir, full_dir = out_dir / "img" / "sq", out_dir / "img" / "full"
    sq_dir.mkdir(parents=True, exist_ok=True)
    full_dir.mkdir(parents=True, exist_ok=True)
    for h in highlights:
        if h.photo is None:
            continue
        with Image.open(edition.root / h.photo.file) as src:
            img = ImageOps.exif_transpose(src).convert("RGB")
        ImageOps.fit(img, (SQUARE_PX, SQUARE_PX), Image.Resampling.LANCZOS).save(
            sq_dir / f"{h.slug}.jpg", quality=JPEG_QUALITY, optimize=True)
        full = img.copy()
        full.thumbnail((FULL_MAX_PX, FULL_MAX_PX), Image.Resampling.LANCZOS)  # never upscales
        full.save(full_dir / f"{h.slug}.jpg", quality=JPEG_QUALITY, optimize=True, progressive=True)
