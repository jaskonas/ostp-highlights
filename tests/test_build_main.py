import re
import pytest
from conftest import assert_links_resolve
from ostp_highlights.build import build
from ostp_highlights.model import ValidationError
from ostp_highlights.render import first_sentence

def squares(html): return re.findall(r'<a class="sq [^"]*"[^>]*>', html)

def test_main_page(site_2025):
    html = (site_2025 / "index.html").read_text("utf-8")
    sq = squares(html)
    assert len(sq) == 168
    assert 'href="highlights/unveiling-americas-ai-action-plan/"' in sq[0]
    assert sum(" ph" in s for s in sq) == 9
    labels = re.findall(r'<h3 class="clabel">([^<]+)</h3>', html)
    assert labels[0] == "Artificial Intelligence" and len(labels) == 8
    assert 'href="report.pdf"' in html and (site_2025 / "report.pdf").exists()
    assert "Office of Science and Technology Policy" in html

def test_links_resolve(site_2025):
    assert_links_resolve(site_2025)

def test_escaping(make_edition, tmp_path):
    ed = make_edition([{"year": 2025, "chapter": "Alpha", "subsection": "S", "title": "Tom & “Jerry” <b>",
                        "text": "Text.", "photo": None, "top_ten_rank": None}])
    out = build(2025, out_dir=tmp_path / "out", editions_dir=ed.root.parent)
    html = (out / "index.html").read_text("utf-8")
    assert "Tom &amp; “Jerry” &lt;b&gt;" in html and "<b>" not in html

def test_failed_build_leaves_previous_site(make_edition, tmp_path):
    out = tmp_path / "out"; out.mkdir(); (out / "keep.txt").write_text("x")
    ed = make_edition([{"year": 2025, "chapter": "Gamma", "subsection": "S", "title": "T",
                        "text": "Text.", "photo": None, "top_ten_rank": None}])
    with pytest.raises(ValidationError):
        build(2025, out_dir=out, editions_dir=ed.root.parent)
    assert (out / "keep.txt").exists()

@pytest.mark.parametrize("text,first", [
    ("On July 23, 2025, the White House released “Winning the AI Race: America’s AI Action Plan,” which "
     "synthesized a whole-of-government strategy to win the AI race and power a new age of American "
     "leadership in science, technology, and global influence. The Plan identifies over 90 actions.",
     "On July 23, 2025, the White House released “Winning the AI Race: America’s AI Action Plan,” which "
     "synthesized a whole-of-government strategy to win the AI race and power a new age of American "
     "leadership in science, technology, and global influence."),
    ("The U.S. Department of Energy announced X. Then Y.", "The U.S. Department of Energy announced X."),
    ("Applications Group, Inc. signed a deal. More.", "Applications Group, Inc. signed a deal."),
    ("No sentence end here", "No sentence end here"),
])
def test_first_sentence(text, first):
    assert first_sentence(text) == first
