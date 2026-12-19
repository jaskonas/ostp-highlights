"""Read the report PDF into highlights, using the fonts the report's layout uses.

Font rules were measured from the 2025 report (see the design spec, section 6):
chapter titles are Instrument Serif 26pt, subsections Instrument Serif Italic 18pt at the left
margin, highlight titles are bold run-ins at the left margin, body text is Instrument Sans 11pt.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pdfplumber

LEFT_MARGIN = 72.0
HEADER_BOTTOM = 60.0   # running header sits above this
FOOTER_TOP = 730.0     # page number sits below this

CHAPTER = ("InstrumentSerif-Regular", 26.0)
HIGHLIGHTS_HEADING = ("InstrumentSerif-Regular", 20.0)
SERIF_ITALIC_18 = ("InstrumentSerif-Italic", 18.0)
ATTRIBUTION = ("InstrumentSerif-Regular", 14.0)
CAPTION = ("InstrumentSans-Italic", 9.0)
BOLD = "InstrumentSans-Bold"
BODY_FONTS = {"InstrumentSans-Regular", "InstrumentSans-Italic", "TimesNewRomanPSMT"}
SUPERSCRIPT_MAX = 8.0

SMALL_WORDS = {"a", "an", "the", "and", "or", "of", "for", "to", "in", "on", "at", "by", "with",
               "from", "into", "as", "via"}


@dataclass
class RawHighlight:
    chapter: str
    subsection: str
    title: str
    text: str
    page: int
    flags: frozenset[str]


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _font(w: dict) -> tuple[str, float]:
    return (w["fontname"].split("+")[-1], round(w["size"], 1))


def _words(pdf_path: Path):
    """Yield (page_number, word) for every word outside the running header and page number."""
    with pdfplumber.open(pdf_path) as pdf:
        for pn, page in enumerate(pdf.pages, 1):
            for w in page.extract_words(extra_attrs=["fontname", "size"], use_text_flow=True):
                if w["top"] < HEADER_BOTTOM or w["top"] > FOOTER_TOP:
                    continue
                yield pn, w


def _touching(prev: dict | None, w: dict) -> bool:
    """True when w continues prev with no space between (a font change or superscript mid-word)."""
    if prev is None:
        return False
    gap = w["x0"] - prev["x1"]
    return -0.5 <= gap < 0.8 and abs(w["bottom"] - prev["bottom"]) < 6


class _Joiner:
    """Join words with a space unless they touch on the page."""

    def __init__(self):
        self.parts: list[str] = []
        self.prev: dict | None = None

    def add(self, w: dict) -> None:
        if self.parts and not _touching(self.prev, w):
            self.parts.append(" ")
        self.parts.append(w["text"])
        self.prev = w

    def text(self) -> str:
        return "".join(self.parts)


def _is_body(f: tuple[str, float]) -> bool:
    return f[1] < SUPERSCRIPT_MAX or (f[0] in BODY_FONTS and f[1] == 11.0)


def _is_bold(f: tuple[str, float]) -> bool:
    return f[0] == BOLD and (f[1] == 11.0 or f[1] < SUPERSCRIPT_MAX)


def _flags(raw_title: str) -> set[str]:
    flags = set()
    if raw_title.rstrip().endswith(":"):
        flags.add("colon")
    rest = raw_title.split()[1:]
    lower = [t for t in rest if t[:1].islower() and t.lower().strip(".,:;") not in SMALL_WORDS]
    if len(lower) >= 2:
        flags.add("sentence_case")
    return flags


def read_highlights(pdf_path: Path) -> list[RawHighlight]:
    out: list[RawHighlight] = []
    chapter = subsection = ""
    run_kind: str | None = None        # "chapter" | "sub" | "quote" while inside a heading run
    run_words: list[str] = []
    title: _Joiner | None = None        # open title being read
    body: _Joiner | None = None         # text of the open highlight
    start_page = 0
    prev: dict | None = None            # previous word that went into title or body

    def close() -> None:
        nonlocal title, body
        if title is not None:
            raw_title = normalize(title.text())
            text = normalize(body.text() if body else "")
            out.append(RawHighlight(
                chapter, subsection, raw_title.rstrip(".:").rstrip(),
                text.lstrip(".:").lstrip(), start_page, frozenset(_flags(raw_title))))
        title = body = None

    def end_run() -> None:
        nonlocal run_kind, run_words, chapter, subsection
        if run_kind == "chapter":
            chapter, subsection = " ".join(run_words), ""
        elif run_kind == "sub":
            subsection = " ".join(run_words)
        run_kind, run_words = None, []

    for pn, w in _words(pdf_path):
        f = _font(w)
        # Heading runs: consecutive words in the same heading font form one heading.
        if f == CHAPTER:
            if run_kind != "chapter":
                end_run(); close(); run_kind = "chapter"
            run_words.append(w["text"])
            continue
        if f == SERIF_ITALIC_18:
            if run_kind not in ("sub", "quote"):
                end_run()
                if abs(w["x0"] - LEFT_MARGIN) < 1 and not w["text"].startswith("“"):
                    close(); run_kind = "sub"
                else:
                    run_kind = "quote"
            run_words.append(w["text"])
            continue
        end_run()
        if f == HIGHLIGHTS_HEADING:
            close()
            continue
        if f == ATTRIBUTION or f == CAPTION:
            continue
        if _is_bold(f):
            prev_bold = prev is not None and _is_bold(_font(prev)) and body is None
            if title is not None and prev_bold:
                title.add(w)
            elif abs(w["x0"] - LEFT_MARGIN) < 1 and f[1] == 11.0:
                close()
                title, body, start_page = _Joiner(), None, pn
                title.add(w)
            elif body is not None:
                body.add(w)   # bold words inside a paragraph stay in the text
            prev = w
            continue
        if _is_body(f) and title is not None:
            if body is None:
                body = _Joiner()
            body.add(w)
            prev = w
    end_run()
    close()
    return out


def body_stream(pdf_path: Path) -> str:
    """All title and body words of the report, in reading order, joined like read_highlights joins them."""
    j = _Joiner()
    for _, w in _words(pdf_path):
        f = _font(w)
        if _is_bold(f) or _is_body(f):
            j.add(w)
    return normalize(j.text())


def verbatim_errors(raws: list[RawHighlight], stream: str) -> list[str]:
    errors = []
    for r in raws:
        if not any(normalize(r.title + sep + r.text) in stream for sep in (". ", ".", ": ", ":", " ")):
            errors.append(f"p{r.page} {r.title!r}: title and text are not a verbatim run of the report")
    return errors
