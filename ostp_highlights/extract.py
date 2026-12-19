"""Read the report PDF into highlights, using the fonts the report's layout uses.

Font rules were measured from the 2025 report (see the design spec, section 6):
chapter titles are Instrument Serif 26pt, subsections Instrument Serif Italic 18pt at the left
margin, highlight titles are bold run-ins at the left margin, body text is Instrument Sans 11pt.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
import re
from dataclasses import dataclass
from pathlib import Path

import pdfplumber

from .model import (REPO_ROOT, Edition, Highlight, Photo, ValidationError, load_edition, slugify,
                    write_highlights)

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


LINE_END_JOINERS = ("-", "–", "—", "‑")


def _same_line(prev: dict, w: dict) -> bool:
    return w["x0"] >= prev["x1"] - 0.5 and abs(w["bottom"] - prev["bottom"]) < 6


def _hyphen_break(prev: dict | None, w: dict) -> bool:
    """True when prev ends a line with a hyphen or dash attached to a word ("first-" / "ever").

    The report never hyphenates ordinary words at line ends, so these are compound words and dashes
    that keep their mark and lose the line break. A dash standing alone keeps its spaces.
    """
    return (prev is not None and len(prev["text"]) > 1 and prev["text"].endswith(LINE_END_JOINERS)
            and not _same_line(prev, w))


class _Joiner:
    """Join words with a space unless they touch on the page or a line ends on a hyphen."""

    def __init__(self):
        self.parts: list[str] = []
        self.prev: dict | None = None

    def add(self, w: dict) -> None:
        if self.parts and not _touching(self.prev, w) and not _hyphen_break(self.prev, w):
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


def verbatim_errors(raws: list[RawHighlight] | list[Highlight], stream: str) -> list[str]:
    errors = []
    for r in raws:
        if not any(normalize(r.title + sep + r.text) in stream for sep in (". ", ".", ": ", ":", " ")):
            where = f"p{r.page}" if hasattr(r, "page") else f"{r.order:03d}-{r.slug}.json"
            errors.append(f"{where} {r.title!r}: title and text are not a verbatim run of the report")
    return errors


# --- Photos ---------------------------------------------------------------------------------

MIN_PHOTO_WIDTH = 1000


@dataclass
class PageImage:
    page: int
    data: bytes
    width: int
    height: int
    caption: str


def _is_jpeg(img: dict) -> bool:
    return any(str(name).strip("/'").endswith("DCTDecode") for name, _ in img["stream"].get_filters())


def read_photos(pdf_path: Path) -> list[PageImage]:
    """The report's photographs (large JPEG images), with the italic caption printed on their page."""
    photos = []
    with pdfplumber.open(pdf_path) as pdf:
        for pn, page in enumerate(pdf.pages, 1):
            images = [im for im in page.images if im["srcsize"][0] >= MIN_PHOTO_WIDTH and _is_jpeg(im)]
            if not images:
                continue
            caption = _Joiner()
            for w in page.extract_words(extra_attrs=["fontname", "size"], use_text_flow=True):
                if _font(w) == CAPTION:
                    caption.add(w)
            for im in images:
                width, height = im["srcsize"]
                photos.append(PageImage(pn, im["stream"].get_rawdata(), int(width), int(height),
                                        normalize(caption.text())))
    return photos


# --- Table of contents -----------------------------------------------------------------------

_TOC_LINE = re.compile(r"^(.+?)\s*\.[.\s]{3,}(\d[\d ]*)$")   # the PDF can split a page number: "5 7"
TOC_PAGES = 8   # the contents sit near the front


def toc_entries(pdf_path: Path) -> list[str]:
    """Headings listed in the report's table of contents (lines with dot leaders and a page number)."""
    entries = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages[:TOC_PAGES]:
            for line in (page.extract_text() or "").splitlines():
                m = _TOC_LINE.match(line.strip())
                if m:
                    entries.append(normalize(m.group(1)))
    return entries


# --- Assembly, review and command -------------------------------------------------------------

def _photo_targets(edition: Edition, highlights: list[Highlight],
                   photos: list[PageImage]) -> list[tuple[PageImage, Highlight]]:
    by_title = {h.title: h for h in highlights}
    pairs = []
    for p in photos:
        title = edition.photo_matches.get(p.page)
        if title is None:
            continue
        if title not in by_title:
            raise ValueError(f"photo_matches page {p.page}: no highlight titled {title!r}")
        pairs.append((p, by_title[title]))
    return pairs


def assemble(edition: Edition, raws: list[RawHighlight], photos: list[PageImage]) -> list[Highlight]:
    highlights: list[Highlight] = []
    used: set[str] = set()
    for order, r in enumerate(raws, 1):
        base = slugify(r.title)
        slug, n = base, 2
        while slug in used:
            slug, n = f"{base}-{n}", n + 1
        used.add(slug)
        highlights.append(Highlight(edition.year, r.chapter, r.subsection, r.title, r.text,
                                    None, None, order, slug))
    missing = set(edition.photo_matches.values()) - {h.title for h in highlights}
    if missing:
        raise ValueError(f"photo_matches names highlights not in the report: {sorted(missing)}")
    photo_of = {h.slug: Photo(f"photos/{h.slug}.jpg", p.caption)
                for p, h in _photo_targets(edition, highlights, photos)}
    return [Highlight(h.year, h.chapter, h.subsection, h.title, h.text, photo_of.get(h.slug),
                      h.top_ten_rank, h.order, h.slug) for h in highlights]


def _cell(s: str) -> str:
    return s.replace("|", "\\|")


SHORT_TEXT = 80   # characters; the 2025 report's shortest highlight text is 336


def _checks(edition: Edition, highlights: list[Highlight], photos: list[PageImage],
            toc: list[str] | None) -> list[str]:
    lines = []
    short = [h for h in highlights if len(h.text) < SHORT_TEXT]
    if short:
        lines += ["", f"**Short or empty text** (under {SHORT_TEXT} characters):", ""]
        lines += [f"- {h.order:03d} {h.title} — “{h.text}”" for h in short]
    homeless = [h for h in highlights if not h.chapter or not h.subsection]
    if homeless:
        lines += ["", "**Not placed under a chapter and subsection heading:**", ""]
        lines += [f"- {h.order:03d} {h.title} (chapter: “{h.chapter}”, subsection: “{h.subsection}”)"
                  for h in homeless]
    if toc is not None:
        headings = list(dict.fromkeys([h.chapter for h in highlights] + [h.subsection for h in highlights]))
        missing = [x for x in headings if x and x not in toc]
        if missing:
            lines += ["", "**Headings not in the table of contents** (a misread heading?):", ""]
            lines += [f"- {x}" for x in missing]
        unused = [x for x in toc if x not in headings and x != "Foreword"]
        if unused:
            lines += ["", "**Table-of-contents entries with no highlights** (a heading the extractor missed?):", ""]
            lines += [f"- {x}" for x in unused]
    stray = [p for p in photos if p.page not in edition.photo_matches]
    if stray:
        lines += ["", "**Photos not attached to a highlight** (add the page to `photo_matches`):", ""]
        lines += [f"- page {p.page}: {p.caption or '(no caption)'}" for p in stray]
    return lines or ["", "Nothing to check."]


def write_review(edition: Edition, raws: list[RawHighlight], highlights: list[Highlight],
                 photos: list[PageImage], toc: list[str] | None = None) -> Path:
    lines = [f"# Extraction review — {edition.year}", "",
             f"Generated by `python -m ostp_highlights.extract {edition.year}` from `{edition.pdf}`. "
             "Re-running with `--force` overwrites this file and the highlight JSON.", "",
             "## Check these"] + _checks(edition, highlights, photos, toc) + ["",
             f"## Counts ({len(highlights)} highlights)", "",
             "| Chapter | Subsection | Highlights |", "|---|---|---:|"]
    pairs = Counter((h.chapter, h.subsection) for h in highlights)
    for (chapter, sub), n in pairs.items():
        lines.append(f"| {_cell(chapter)} | {_cell(sub)} | {n} |")
    lines += ["", "| Chapter | Highlights |", "|---|---:|"]
    for chapter, n in Counter(h.chapter for h in highlights).items():
        lines.append(f"| {_cell(chapter)} | {n} |")
    lines += ["", "## Photo matches", "",
              "Each photo is attached to the highlight named for its page in `edition.json` "
              "(`photo_matches`). Check that each pairing is right.", "",
              "| Page | Caption | Highlight |", "|---:|---|---|"]
    matched = {p.page: h for p, h in _photo_targets(edition, highlights, photos)}
    for p in photos:
        h = matched.get(p.page)
        lines.append(f"| {p.page} | {_cell(p.caption) or '*(no caption)*'} | "
                     f"{_cell(h.title) if h else '**not matched**'} |")
    lines += ["", "## Possible sub-items", "",
              "Bold run-in titles that may be part of the highlight before them rather than "
              "highlights of their own. `colon`: the title ends with a colon and introduces a list. "
              "`sentence_case`: the title is in sentence case, unlike the others.", "",
              "| Page | Title | Flag |", "|---:|---|---|"]
    flagged = [r for r in raws if r.flags]
    for r in flagged:
        lines.append(f"| {r.page} | {_cell(r.title)} | {', '.join(sorted(r.flags))} |")
    if not flagged:
        lines.append("| | *(none)* | |")
    path = edition.root / "review.md"
    path.write_text("\n".join(lines) + "\n", "utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ostp_highlights.extract",
                                 description="Extract one edition's highlights from its report PDF.")
    ap.add_argument("year", type=int)
    ap.add_argument("--editions-dir", type=Path, default=REPO_ROOT / "editions")
    ap.add_argument("--force", action="store_true", help="overwrite existing highlight files")
    args = ap.parse_args(argv)

    try:
        edition = load_edition(args.editions_dir / str(args.year))
    except ValidationError as e:
        print("\n".join(e.errors), file=sys.stderr)
        return 1
    folder = edition.root / "highlights"
    existing = sorted(folder.glob("*.json")) if folder.is_dir() else []
    if existing and not args.force:
        print(f"refusing to overwrite {len(existing)} highlight files; re-run with --force", file=sys.stderr)
        return 1

    pdf = edition.root / edition.pdf
    raws = read_highlights(pdf)
    photos = read_photos(pdf)
    highlights = assemble(edition, raws, photos)

    # Overwrite files in place and delete only the ones no longer produced: deleting and recreating
    # every file makes iCloud and similar sync tools leave "name 2.json" conflict copies behind.
    write_highlights(edition, highlights)
    keep = {f"{h.order:03d}-{h.slug}.json" for h in highlights}
    for f in existing:
        if f.name not in keep:
            f.unlink()
    (edition.root / "photos").mkdir(exist_ok=True)
    for p, h in _photo_targets(edition, highlights, photos):
        (edition.root / f"photos/{h.slug}.jpg").write_bytes(p.data)
    review = write_review(edition, raws, highlights, photos, toc=toc_entries(pdf))
    print(f"wrote {len(highlights)} highlights, {len(photos)} photos and {review.relative_to(edition.root.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
