import html
import json
import re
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
    "url": "https://example.org/highlights/",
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
            slug = slugify(str(h.get("title", f"untitled-{i}")))
            (root / "highlights" / f"{i:03d}-{slug}.json").write_text(
                json.dumps(h, ensure_ascii=False, indent=2), "utf-8")
        return load_edition(root)

    return _make


@pytest.fixture(scope="session")
def site_2025(tmp_path_factory):
    """The real 2025 edition, built once per test session into a temporary folder."""
    from ostp_highlights.build import build
    return build(2025, out_dir=tmp_path_factory.mktemp("site") / "2025")


_LINK_RE = re.compile(r'(?:href|src)="([^"]*)"|url\(\'([^\']*)\'\)')


def assert_links_resolve(site: Path) -> None:
    """Every relative href, src and CSS url() in every built page points at a file inside the site."""
    site = site.resolve()
    broken = []
    for page in sorted(site.rglob("*.html")):
        for m in _LINK_RE.finditer(page.read_text("utf-8")):
            url = html.unescape(m.group(1) if m.group(1) is not None else m.group(2))
            if not url:
                broken.append(f"{page.relative_to(site)} → (empty link)")
                continue
            if url.startswith(("http:", "https:", "mailto:", "#", "data:")):
                continue
            target = (page.parent / url.split("#")[0]).resolve()
            if url.split("#")[0].endswith("/"):
                target = target / "index.html"
            if not target.is_file() or site not in target.parents:
                broken.append(f"{page.relative_to(site)} → {url}")
    assert not broken, f"{len(broken)} broken links, e.g. {broken[:5]}"
