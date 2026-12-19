from collections import Counter
import pytest
from ostp_highlights.model import REPO_ROOT
from ostp_highlights.extract import body_stream, read_highlights, verbatim_errors

@pytest.fixture(scope="module")
def raws():
    return read_highlights(REPO_ROOT / "editions/2025/report.pdf")

COUNTS = {"Artificial Intelligence": 52, "Quantum Technology": 14, "Nuclear Technologies": 17,
          "Biotechnology & Health": 12, "Advanced Transportation": 29, "Space": 19,
          "Spectrum and 6G": 11, "Advanced Manufacturing and Materials": 14}
CAPTIONS = ["President Trump signing executive orders at the launch of America's AI Action Plan",
            "President Trump and industry CEOs at the Pennsylvania Energy and Innovation Summit",
            "First Lady Melania Trump with military families at Camp Lejeune",
            "President Donald Trump signs executive orders regarding nuclear energy",
            "Signs an Executive Order to Accelerate Pediatric Cancer Research",
            "delivering remarks at Advanced Air Mobility event",
            "at signing of “Ensuring American Space Superiority” Executive Order",
            "President Trump visiting U.S. Steel Mon Valley Works"]

def by_title(raws): return {r.title: r for r in raws}

def test_counts(raws):
    assert len(raws) == 168
    assert dict(Counter(r.chapter for r in raws)) == COUNTS
    assert len({(r.chapter, r.subsection) for r in raws}) == 34
    assert (raws[0].title, raws[0].subsection) == ("Unveiling America’s AI Action Plan", "AI Innovation")

def test_exact_text(raws):
    assert by_title(raws)["Training Small Businesses to Leverage AI"].text == (
        "Through Small Business Development Centers (SBDCs), the Small Business Administration is on "
        "track to have trained 100,000 small businesses in AI over three years. In partnership with the "
        "private sector, the SBDC network is helping entrepreneurs start and grow small businesses by "
        "hosting trainings, webinars, and one-on-one counseling on AI solutions for businesses.")

def test_caption_inside_paragraph_is_removed(raws):
    t = by_title(raws)["Launching the Genesis Mission to Leverage AI for Science"].text
    assert t.startswith("On November 24, 2025, President Trump signed Executive Order 14363")
    assert t.endswith("to advance the Genesis Mission.")
    assert ("The American Science Cloud, which was introduced in President Trump’s One Big "
            "Beautiful Bill and appropriated $150 million") in t

def test_no_leaks(raws):
    for r in raws:
        assert "TRUMP ADMINISTRATION SCIENCE" not in r.text
        assert not any(c in r.text for c in CAPTIONS), r.title
        assert not r.title.endswith((".", ":")) and not r.text.startswith((".", ":"))
        assert len(r.text) > 40, r.title

def test_title_edge_cases(raws):
    t = by_title(raws)
    assert "Modernizing Permitting Technology and Data for the 21st Century" in t
    assert t["Building a Domestic Nuclear Fuel Supply for Advanced Nuclear Reactors"].flags == {"colon"}
    assert t["Establishing a domestic uranium enrichment capacity"].flags == {"sentence_case"}
    assert t["Strengthening U.S. leadership in Next-Generation Wireless Technologies"].flags == frozenset()

def test_verbatim(raws):
    assert verbatim_errors(raws, body_stream(REPO_ROOT / "editions/2025/report.pdf")) == []


def test_line_end_hyphens_and_dashes_join_without_space(raws):
    t = by_title(raws)
    assert "2.5-gigapixel Andromeda" in t["Building a Flagship Observatory and Telescope"].text
    assert "M-25-34/NSTM-2," in "".join(r.text for r in raws)
    assert "“Build–Innovate–Grow”" in "".join(r.text for r in raws)
    # Spaced dashes in the middle of a line keep their spaces.
    assert "Space Force Station – Kennedy Space Center" in t["Celebrating a Record Year for Space Launches"].text
    import re
    for r in raws:
        assert not re.search(r"\w[-–—‑] \w", r.text), (r.title, re.search(r"\S*\w[-–—‑] \w\S*", r.text).group(0))
