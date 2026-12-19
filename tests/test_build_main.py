import re
import pytest
from conftest import assert_links_resolve
from ostp_highlights.build import build
from ostp_highlights.model import REPO_ROOT, ValidationError, load_edition, load_highlights
from ostp_highlights.render import first_sentence

def squares(html): return re.findall(r'<a class="sq [^"]*"[^>]*>', html)

def test_main_page(site_2025):
    html = (site_2025 / "index.html").read_text("utf-8")
    sq = squares(html)
    assert len(sq) == 168
    assert 'href="highlights/unveiling-americas-ai-action-plan/"' in sq[0]
    hs = load_highlights(load_edition(REPO_ROOT / "editions/2025"))   # Jon may add photos
    assert sum(" ph" in s for s in sq) == sum(h.photo is not None for h in hs) >= 9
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


ONE = [{"year": 2025, "chapter": "Alpha", "subsection": "S", "title": "T", "text": "Text.",
        "photo": None, "top_ten_rank": None}]


def test_build_refuses_to_replace_a_folder_it_did_not_make(make_edition, tmp_path):
    ed = make_edition(ONE)
    out = tmp_path / "precious"; out.mkdir(); (out / "thesis.txt").write_text("keep")
    with pytest.raises(ValidationError) as e:
        build(2025, out_dir=out, editions_dir=ed.root.parent)
    assert (out / "thesis.txt").read_text() == "keep"
    assert "not a site this build made" in e.value.errors[0]


def test_build_replaces_its_own_previous_output(make_edition, tmp_path):
    ed = make_edition(ONE)
    out = build(2025, out_dir=tmp_path / "o", editions_dir=ed.root.parent)
    (out / "stale.txt").write_text("x")
    build(2025, out_dir=out, editions_dir=ed.root.parent)
    assert (out / "index.html").exists() and not (out / "stale.txt").exists()


def test_output_guard_refuses_repo_home_and_editions(make_edition):
    from ostp_highlights.build import check_out_dir
    from ostp_highlights.model import REPO_ROOT
    from pathlib import Path
    ed = make_edition(ONE)
    for bad in (REPO_ROOT, REPO_ROOT / "editions", Path.home(), Path("/"), ed.root, ed.root.parent,
                ed.root.parent.parent):
        with pytest.raises(ValidationError):
            check_out_dir(bad, ed.root.parent)


def test_built_site_is_readable_by_a_web_server(make_edition, tmp_path):
    import stat
    ed = make_edition(ONE)
    out = build(2025, out_dir=tmp_path / "o", editions_dir=ed.root.parent)
    assert stat.S_IMODE(out.stat().st_mode) & 0o055 == 0o055


def test_missing_report_is_listed_with_highlight_errors(make_edition, tmp_path):
    ed = make_edition([{**ONE[0], "chapter": "Gamma"}])
    (ed.root / "report.pdf").unlink()
    with pytest.raises(ValidationError) as e:
        build(2025, out_dir=tmp_path / "o", editions_dir=ed.root.parent)
    assert len(e.value.errors) == 2
