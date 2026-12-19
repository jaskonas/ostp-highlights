"""The committed 2025 highlight files, which Jon may hand-edit, must still be the report's own words."""
import pdfplumber
import pytest

from ostp_highlights.extract import body_stream, verbatim_errors
from ostp_highlights.model import REPO_ROOT, load_edition, load_highlights

PDF = REPO_ROOT / "editions/2025/report.pdf"
DASHES = ("-", "–", "—", "‑")


@pytest.fixture(scope="module")
def highlights():
    return load_highlights(load_edition(REPO_ROOT / "editions/2025"))


def test_committed_titles_and_text_are_verbatim(highlights):
    assert verbatim_errors(highlights, body_stream(PDF)) == []


def _pdf_words():
    """Words as the PDF spells them, from its own characters and spaces (independent of the extractor)."""
    words = []
    with pdfplumber.open(PDF) as pdf:
        for page in pdf.pages:
            line, last = [], None
            for c in page.chars:
                if last is not None and abs(c["bottom"] - last["bottom"]) > 3 and c["size"] > 8 and last["size"] > 8:
                    words += "".join(line).split(); line = []
                line.append(c["text"]); last = c
            words += "".join(line).split()
    joined = {a + b for a, b in zip(words, words[1:]) if a.endswith(DASHES)}   # compounds split at a line end
    return set(words) | joined


def test_every_word_is_spelled_as_in_the_pdf(highlights):
    known = _pdf_words()
    def ok(w, last_title_word=False):   # a title's run-in period or colon is dropped on purpose
        return w in known or (last_title_word and (w + "." in known or w + ":" in known))
    odd = []
    for h in highlights:
        words = h.title.split()
        odd += [(h.slug, w) for i, w in enumerate(words) if not ok(w, i == len(words) - 1)]
    odd += [(h.slug, w) for h in highlights for w in h.text.split() if not ok(w)]
    assert odd == [], odd[:10]
