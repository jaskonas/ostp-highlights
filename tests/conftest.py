import json
from pathlib import Path

import pytest

from ostp_highlights.model import load_edition, slugify

MIN_EDITION = {
    "year": 2025,
    "title": "Test Highlights",
    "report_title": "Test Report",
    "label": "Test",
    "published": "January 2026",
    "pdf": "report.pdf",
    "pages": 1,
    "summary": "A test edition.",
    "chapters": [
        {"name": "Alpha", "color": "blue", "pattern": "solid"},
        {"name": "Beta", "color": "red", "pattern": "hatch"},
    ],
    "photo_matches": {},
}


@pytest.fixture
def make_edition(tmp_path):
    """Write a minimal edition under tmp_path/editions/2025 holding the given highlight dicts."""

    def _make(highlights: list[dict]):
        root = tmp_path / "editions" / "2025"
        (root / "highlights").mkdir(parents=True)
        (root / "edition.json").write_text(json.dumps(MIN_EDITION), "utf-8")
        (root / "report.pdf").write_bytes(b"%PDF-1.4 placeholder\n")
        for i, h in enumerate(highlights, 1):
            slug = slugify(h.get("title", f"untitled-{i}"))
            (root / "highlights" / f"{i:03d}-{slug}.json").write_text(
                json.dumps(h, ensure_ascii=False, indent=2), "utf-8")
        return load_edition(root)

    return _make
