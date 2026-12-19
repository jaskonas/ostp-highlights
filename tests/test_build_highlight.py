import re
from markupsafe import escape

from conftest import assert_links_resolve
from ostp_highlights.build import build
from ostp_highlights.model import REPO_ROOT, load_edition, load_highlights


def test_every_highlight_has_a_page(site_2025):
    assert len(list((site_2025 / "highlights").glob("*/index.html"))) == 168

def test_action_plan_page(site_2025):
    html = (site_2025 / "highlights/unveiling-americas-ai-action-plan/index.html").read_text("utf-8")
    assert "<h1" in html and "Unveiling America’s AI Action Plan" in html
    assert "2025 · Artificial Intelligence · AI Innovation" in html
    assert 'src="../../img/full/unveiling-americas-ai-action-plan.jpg"' in html
    assert 'alt="Unveiling America’s AI Action Plan"' in html
    first = load_highlights(load_edition(REPO_ROOT / "editions/2025"))[0]
    if first.photo.caption:
        assert f"{escape(first.photo.caption)}</figcaption>" in html
    assert "and investing in a skilled AI workforce.</p>" in html
    mini = re.findall(r'<a class="sq [^"]*"[^>]*>', html)
    assert len(mini) == 168
    cur = [m for m in mini if " cur" in m]
    assert len(cur) == 1 and 'href="../../highlights/unveiling-americas-ai-action-plan/"' in cur[0]
    assert 'rel="prev"' not in html
    assert re.search(r'rel="next"[^>]*>Removing Barriers to American AI Innovation', html)

def test_chapter_boundary_next(site_2025):
    hs = load_highlights(load_edition(REPO_ROOT / "editions/2025"))
    assert hs[51].chapter == "Artificial Intelligence" and hs[52].chapter == "Quantum Technology"
    html = (site_2025 / f"highlights/{hs[51].slug}/index.html").read_text("utf-8")
    assert re.search(rf'rel="next" href="../../highlights/{hs[52].slug}/"', html) or \
           re.search(rf'href="../../highlights/{hs[52].slug}/" rel="next"', html)

def test_top_ten_tag(make_edition, tmp_path):
    ed = make_edition([{"year": 2025, "chapter": "Alpha", "subsection": "S", "title": "Ranked",
                        "text": "Text.", "photo": None, "top_ten_rank": 4}])
    out = build(2025, out_dir=tmp_path / "o", editions_dir=ed.root.parent)
    assert "Top Ten · No. 4" in (out / "highlights/ranked/index.html").read_text("utf-8")

def test_links_resolve_after_highlights(site_2025):
    assert_links_resolve(site_2025)
