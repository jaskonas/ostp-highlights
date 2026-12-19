import html
import re

import pdfplumber

from conftest import assert_links_resolve
from ostp_highlights.build import build
from ostp_highlights.extract import normalize
from ostp_highlights.model import REPO_ROOT


def test_top_ten_empty_state(make_edition, tmp_path):
    ed = make_edition([{"year": 2025, "chapter": "Alpha", "subsection": "S", "title": "T", "text": "Text.",
                        "photo": None, "top_ten_rank": None}])
    out = build(2025, out_dir=tmp_path / "o", editions_dir=ed.root.parent)
    assert "No highlights have been ranked yet." in (out / "top-ten/index.html").read_text("utf-8")

def test_top_ten_rows_and_warning(make_edition, tmp_path, capsys):
    rows = [{"year": 2025, "chapter": "Alpha", "subsection": "S", "title": t,
             "text": f"{t} did a thing. More.", "photo": None, "top_ten_rank": r}
            for t, r in [("Third", 3), ("First", 1), ("Unranked", None), ("Second", 2)]]
    out = build(2025, out_dir=tmp_path / "o", editions_dir=make_edition(rows).root.parent)
    html = (out / "top-ten/index.html").read_text("utf-8")
    assert re.findall(r'<span class="tt-t">([^<]+)</span>', html) == ["First", "Second", "Third"]
    assert "First did a thing." in html and "More." not in html
    assert "Top Ten: 3 of 10 ranks set" in capsys.readouterr().err

def test_about(site_2025):
    html = (site_2025 / "about/index.html").read_text("utf-8")
    assert 'href="../report.pdf"' in html and "Michael J. Kratsios" in html
    assert "!" not in (REPO_ROOT / "editions/2025/about.html").read_text("utf-8")

def test_foreword_is_verbatim():
    about = (REPO_ROOT / "editions/2025/about.html").read_text("utf-8")
    quote = re.search(r'<blockquote class="foreword">(.*?)</blockquote>', about, re.S).group(1)
    paras = [html.unescape(p) for p in re.findall(r"<p>(.*?)</p>", quote, re.S)]
    page5 = normalize(pdfplumber.open(REPO_ROOT / "editions/2025/report.pdf").pages[4].extract_text())
    assert len(paras) >= 3
    assert all(normalize(p) in page5 for p in paras)

def test_all_links_resolve(site_2025):
    assert_links_resolve(site_2025)
