import re
from urllib.parse import quote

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


TRICKY = "Fish & Chips’ Return"


def _tricky_page(make_edition, tmp_path):
    ed = make_edition([{"year": 2025, "chapter": "Alpha", "subsection": "S", "title": TRICKY,
                        "text": "First sentence here. Second one.", "photo": None, "top_ten_rank": None}])
    out = build(2025, out_dir=tmp_path / "o", editions_dir=ed.root.parent)
    return (out / "highlights/fish-and-chips-return/index.html").read_text("utf-8")


def test_highlight_page_has_its_own_link_preview(make_edition, tmp_path):
    html = _tricky_page(make_edition, tmp_path)
    page = "https://example.org/highlights/highlights/fish-and-chips-return/"
    assert f'<link rel="canonical" href="{page}">' in html
    assert '<meta name="description" content="First sentence here.">' in html
    assert html.count('name="description"') == 1
    assert '<meta property="og:type" content="article">' in html
    assert '<meta property="og:site_name" content="Test Highlights">' in html
    assert '<meta property="og:title" content="Fish &amp; Chips’ Return">' in html
    assert '<meta property="og:description" content="First sentence here.">' in html
    assert f'<meta property="og:url" content="{page}">' in html
    assert ('<meta property="og:image" content="https://example.org/highlights/img/share/'
            'fish-and-chips-return.jpg">') in html
    assert '<meta property="og:image:width" content="1200">' in html
    assert '<meta property="og:image:height" content="630">' in html
    assert '<meta property="og:image:alt" content="Fish &amp; Chips’ Return">' in html
    assert '<meta name="twitter:card" content="summary_large_image">' in html


def test_other_pages_keep_the_edition_description(site_2025):
    html = (site_2025 / "index.html").read_text("utf-8")
    assert 'og:title' not in html and html.count('name="description"') == 1


def test_share_row_links_are_encoded_and_script_free(make_edition, tmp_path):
    html = _tricky_page(make_edition, tmp_path)
    page = quote("https://example.org/highlights/highlights/fish-and-chips-return/", safe="")
    assert f'href="https://x.com/intent/tweet?text={quote(TRICKY, safe="")}&amp;url={page}"' in html
    assert f'href="https://www.linkedin.com/sharing/share-offsite/?url={page}"' in html
    assert f'href="https://www.facebook.com/sharer/sharer.php?u={page}"' in html
    assert html.count('target="_blank" rel="noopener noreferrer"') == 3
    assert '<button type="button" class="sh-b" data-share hidden>Share…</button>' in html
    assert ('<button type="button" class="sh-b" data-copy="https://example.org/highlights/highlights/'
            'fish-and-chips-return/" hidden>Copy link</button>') in html
    assert '<p class="sh-status" role="status"></p>' in html
    assert html.index('class="share"') < html.index('class="pn"')
    assert '<script src="../../static/js/share.js" defer></script>' in html


def test_no_page_loads_a_script_from_elsewhere(site_2025):
    for page in site_2025.rglob("*.html"):
        assert '<script src="http' not in page.read_text("utf-8"), page
