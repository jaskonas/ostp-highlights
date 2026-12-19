# OSTP Science & Technology Highlights Site Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extract the 168 highlights of the 2025 OSTP report into one JSON file each. Then build a standalone static site from them, in the OSTP brand, with these pages:
- a main page with a histogram of squares
- one page per highlight
- a Top Ten page
- an About page
- the PDF itself

**Architecture:** One Python package, `ostp_highlights`, with two commands:
- `extract` reads the report PDF with pdfplumber. Font rules identify headings, bold run-in titles, body text and captions. It writes `editions/<year>/highlights/NNN-<slug>.json`, the photos and a review report.
- `build` validates those files and renders Jinja2 templates into `site/<year>/`, using relative links only.

The JSON files are the source of truth once Jon has reviewed them.

**Tech Stack:** Python ≥ 3.12 (the machine has 3.15.3), Jinja2 3.1.6, pdfplumber 0.11.11, Pillow 13.0.0, pytest 9.2.0. Plain CSS, with no JavaScript needed.

**Spec:** `docs/superpowers/specs/2026-12-18-ostp-highlights-design.md`. Read it with this plan. Mockup screenshots and the CSS that produced them are in `docs/mockups/` and `docs/mockups/generators/`.

## Global Constraints

- The project root is `~/Documents/GitHub/ostp-highlights/`. Work in a virtual environment at `.venv`. Dependencies are pinned exactly in `requirements.txt`: `Jinja2==3.1.6`, `pdfplumber==0.11.11`, `pillow==13.0.0`, `pytest==9.2.0`. Don't use PyMuPDF.
- **Highlight JSON:**
  - Exactly these keys, in this order: `year, chapter, subsection, title, text, photo, top_ten_rank`.
  - `photo` is `null` or `{"file": "photos/<slug>.jpg", "caption": "<text or empty>"}`.
  - `top_ten_rank` is `null` or 1–10, unique per year.
  - Files are UTF-8, written with `ensure_ascii=False, indent=2` and a trailing newline.
- **Text:** highlight `title` and `text` are the report's words, verbatim, with its typography (curly quotes, en/em dashes). Never paraphrase. Site copy has no exclamation marks, hype words, emoji or electoral framing.
- **Brand values:**
  - colors: vellum `#FAF6EC`, ink `#0E1A2B`, slate `#4B5568`, linen `#E6DDC6`, bronze `#8C6A1E`, navy `#1F3A60`, antique-gold `#C9A55A`
  - fonts: Cinzel 600, Source Serif 4 400/400-italic/600, Public Sans 400/600, self-hosted woff2
  - no box-shadows
  - wordmark: "Office of Science and Technology Policy" in Cinzel caps, navy, over a 1.2px antique-gold arc whose rise is 8% of its width
- **Squares:**
  - 28×28px, `box-sizing:border-box`, 1px ink outline, 3px gap
  - the overlay layer (`::before`) is at `opacity: .8`
  - primaries: red `#D52B1E`, yellow `#F2C200`, blue `#1F4E9F`
  - patterns: `solid`, `hatch` (45° stripes, 2.6px on a 6px pitch), `dot` (≈2.1px dots on a 6.5px grid)
  - 4 squares per column row, filling bottom-up (`flex-wrap: wrap-reverse`)
  - Top Ten rank: a 12px ink corner tab, top-left, with 8.5px Public Sans vellum digits
- **Responsive:**
  - The histogram wrapper is a size container. Below 1080px of its own width (`@container (max-width: 1079px)`), chapters stack as full-width blocks: name on the left, count on the right, squares wrapping left to right, top to bottom.
  - Below a viewport of 1168px (`@media (max-width: 1167px)`), the page padding drops from 44px to 20px and the header stacks.
- **Links:** every `href` and `src` in the built site is relative. Each page gets a `root` variable: `""` for `index.html`, `"../"` for `top-ten/` and `about/`, and `"../../"` for `highlights/<slug>/`. The site must work from any sub-path and from `python -m http.server`.
- **Publishing:** `site/` is never committed and never published anywhere. The brand kit is marked Draft/Deliberative.
- **Git:** there's no remote, so nothing is pushed. Commit on the branch `build-site`, never directly on `main` after the first commit.

## Review Focus

These are the input classes and failure modes most likely to bite a real user, with what a reasonable person would expect from each. Each one is pinned by a test in the task named.

1. **Re-running extraction after Jon has hand-edited the JSON.** It must refuse to overwrite without `--force` and leave the files byte-identical (Task 3).
2. **A highlight paragraph interrupted by a photo caption, a pull quote or a page break.** The text must still be one continuous paragraph, with no caption, running header or page number inside it. The Genesis Mission golden test covers this (Task 2).
3. **A hand-edited JSON file with a mistake:**
   - an extra key
   - an unknown chapter
   - a duplicate or out-of-range rank
   - a missing photo file or caption key

   The build must fail with a message naming the file and the problem. It must collect every error, not just the first, and leave any previous `site/<year>/` untouched (Tasks 1 and 4).
4. **The site served from a sub-path, or opened through `http.server`.** Every relative link and image must resolve. A link-checker test walks every built page (Tasks 4–6).
5. **Titles with `&`, curly quotes, `$`, parentheses or "U.S.".** The slug must be correct, the HTML properly escaped, and the Top Ten excerpt must not stop at "U.S." or "Inc." (Tasks 1, 4 and 6).

---

### Task 1: Project setup, data model and validation

**Files:**
- Create: `.gitignore` (`.venv/`, `site/`, `__pycache__/`, `.pytest_cache/`, `.superpowers/`)
- Create: `requirements.txt`, `ostp_highlights/__init__.py`, `ostp_highlights/model.py`
- Create: `editions/2025/edition.json`
- Copy: `editions/2025/report.pdf` from `~/Downloads/WHOSTP-2025-Wins.pdf`
- Copy: `static/fonts/` from the brainstorm content dir `~/.claude/jobs/d66d2844/tmp/mockups/.superpowers/brainstorm/55060-1797640774/content/*.woff2` (6 files: `cinzel-latin-600-normal`, `source-serif-4-latin-{400-normal,400-italic,600-normal}`, `public-sans-latin-{400,600}-normal`). If that folder is gone, read the same files from the "OSTP Brand System" artifact (`f60d4ebc-b9bb-404e-a061-c5452dac9283`, `project/fonts/`).
- Test: `tests/conftest.py`, `tests/test_model.py`

**Interfaces:**
- Produces, in `ostp_highlights/model.py`:
  - `REPO_ROOT: Path` (the repo directory)
  - `FIELDS = ("year", "chapter", "subsection", "title", "text", "photo", "top_ten_rank")`
  - `COLORS = {"red": "#D52B1E", "yellow": "#F2C200", "blue": "#1F4E9F"}`, `PATTERNS = ("solid", "hatch", "dot")`
  - `class ValidationError(Exception)` with `.errors: list[str]`. Each message starts with the file's name (e.g. `"007-foo.json: unknown key 'date'"`).
  - `@dataclass(frozen=True) Photo(file: str, caption: str)`
  - `@dataclass(frozen=True) Highlight(year: int, chapter: str, subsection: str, title: str, text: str, photo: Photo | None, top_ten_rank: int | None, order: int, slug: str)` with `to_json() -> dict`. That returns exactly `FIELDS`; `order` and `slug` come from the file name and aren't stored.
  - `@dataclass(frozen=True) Chapter(name: str, color: str, pattern: str)`
  - `@dataclass(frozen=True) Edition(year: int, title: str, report_title: str, label: str, published: str, pdf: str, pages: int, summary: str, chapters: tuple[Chapter, ...], photo_matches: dict[int, str], root: Path)`
  - `slugify(title: str) -> str`
  - `load_edition(root: Path) -> Edition`
  - `load_highlights(edition: Edition) -> list[Highlight]` (sorted by `order`; raises `ValidationError` carrying all errors)
  - `write_highlights(edition: Edition, highlights: list[Highlight]) -> None` (writes `highlights/{order:03d}-{slug}.json`)
- Produces, in `tests/conftest.py`: the fixture `make_edition(tmp_path) -> Callable[[list[dict]], Edition]`. It writes into `tmp_path / "editions" / "2025"`, so `ed.root.parent` is a valid `editions_dir`:
  - a minimal `edition.json`: year 2025, chapters "Alpha" blue/solid and "Beta" red/hatch, `photo_matches` `{}`, `"pdf": "report.pdf"`, plus the other `Edition` keys with short placeholder values
  - a placeholder `report.pdf` (any bytes)
  - the given highlight dicts as `001-…`, `002-…` files, with slugs from their titles

  It returns `load_edition(root)`.

- [ ] **Step 1: Initialize the repo.** Run `git init -b main` in the project root, then commit the existing `docs/` as "docs: design spec, mockups and plan". Then `git switch -c build-site`. Create `.venv` with `python3 -m venv .venv` and run `.venv/bin/pip install -r requirements.txt`. Expected: `.venv/bin/python -c "import jinja2, pdfplumber, PIL"` exits 0.

- [ ] **Step 2: Write `editions/2025/edition.json`** with exactly this data (it's fixed by the spec):

```json
{
  "year": 2025,
  "title": "Science & Technology Highlights",
  "report_title": "Trump Administration Science & Technology Highlights: Year One",
  "label": "Year One",
  "published": "January 2026",
  "pdf": "report.pdf",
  "pages": 66,
  "summary": "Wins throughout the national science and technology ecosystem during the first year of the second Trump Administration.",
  "chapters": [
    {"name": "Artificial Intelligence", "color": "blue", "pattern": "solid"},
    {"name": "Quantum Technology", "color": "blue", "pattern": "hatch"},
    {"name": "Nuclear Technologies", "color": "yellow", "pattern": "solid"},
    {"name": "Biotechnology & Health", "color": "red", "pattern": "solid"},
    {"name": "Advanced Transportation", "color": "red", "pattern": "hatch"},
    {"name": "Space", "color": "blue", "pattern": "dot"},
    {"name": "Spectrum and 6G", "color": "yellow", "pattern": "hatch"},
    {"name": "Advanced Manufacturing and Materials", "color": "red", "pattern": "dot"}
  ],
  "photo_matches": {
    "8": "Unveiling America’s AI Action Plan",
    "9": "Building AI Supercomputers",
    "14": "Incentivizing AI Infrastructure Buildout",
    "22": "Launching Fostering the Future Together",
    "29": "Enabling a Nuclear Renaissance",
    "36": "Unlocking Cures for Pediatric Cancer",
    "41": "Setting a Bold, Decade-Long Course for American Leadership in Advanced Air Mobility",
    "50": "Enabling a Meaningful and Sustained Presence on the Moon",
    "61": "Advancing Manufacturing Innovation"
  }
}
```

- [ ] **Step 3: Write the failing tests** in `tests/test_model.py`:

```python
import pytest
from ostp_highlights.model import (FIELDS, REPO_ROOT, ValidationError, load_edition,
                                   load_highlights, slugify)

@pytest.mark.parametrize("title,slug", [
    ("Unveiling America’s AI Action Plan", "unveiling-americas-ai-action-plan"),
    ("Biotechnology & Health", "biotechnology-and-health"),
    ("Launching America’s Electric Vertical Takeoff and Landing (eVTOL) Revolution",
     "launching-americas-electric-vertical-takeoff-and-landing-evtol-revolution"),
    ("Relaunching Biden’s Broken Broadband Initiative to Connect Americans and Save $21 billion",
     "relaunching-bidens-broken-broadband-initiative-to-connect-americans-and-save-21"),
    ("Strengthening U.S. leadership in Next-Generation Wireless Technologies",
     "strengthening-u-s-leadership-in-next-generation-wireless-technologies"),
])
def test_slugify(title, slug):
    assert slugify(title) == slug

def test_load_edition_2025():
    ed = load_edition(REPO_ROOT / "editions" / "2025")
    assert [c.name for c in ed.chapters][0] == "Artificial Intelligence"
    assert len(ed.chapters) == 8
    assert ed.photo_matches[29] == "Enabling a Nuclear Renaissance"

GOOD = {"year": 2025, "chapter": "Alpha", "subsection": "One", "title": "First Thing",
        "text": "Did a thing.", "photo": None, "top_ten_rank": None}

def test_round_trip(make_edition):
    ed = make_edition([GOOD, {**GOOD, "title": "Second Thing", "top_ten_rank": 1}])
    hs = load_highlights(ed)
    assert [h.slug for h in hs] == ["first-thing", "second-thing"]
    assert [h.order for h in hs] == [1, 2]
    assert list(hs[1].to_json()) == list(FIELDS)

@pytest.mark.parametrize("bad,needle", [
    ({**GOOD, "date": "x"}, "unknown key 'date'"),
    ({k: v for k, v in GOOD.items() if k != "text"}, "missing key 'text'"),
    ({**GOOD, "chapter": "Gamma"}, "unknown chapter 'Gamma'"),
    ({**GOOD, "top_ten_rank": 11}, "top_ten_rank must be 1-10"),
    ({**GOOD, "photo": {"file": "photos/nope.jpg", "caption": ""}}, "photo file not found"),
    ({**GOOD, "photo": {"file": "photos/x.jpg"}}, "photo needs 'file' and 'caption'"),
])
def test_validation_names_file_and_problem(make_edition, bad, needle):
    ed = make_edition([GOOD, bad])
    with pytest.raises(ValidationError) as e:
        load_highlights(ed)
    assert any(m.startswith("002-") and needle in m for m in e.value.errors)

def test_duplicate_rank_and_all_errors_collected(make_edition):
    ed = make_edition([{**GOOD, "top_ten_rank": 3}, {**GOOD, "title": "B", "top_ten_rank": 3},
                       {**GOOD, "title": "C", "chapter": "Gamma"}])
    with pytest.raises(ValidationError) as e:
        load_highlights(ed)
    assert len(e.value.errors) == 2
    assert any("duplicate top_ten_rank 3" in m for m in e.value.errors)
```

- [ ] **Step 4: Run them and watch them fail.** Run: `.venv/bin/pytest tests/test_model.py -q`. Expected: FAIL, with `ModuleNotFoundError: ostp_highlights.model`.

- [ ] **Step 5: Implement `ostp_highlights/model.py` and the `make_edition` fixture.**
  - `slugify`:
    1. replace `&` with ` and `
    2. delete `’ ' “ ” "`
    3. NFKD-normalize to ASCII
    4. lowercase
    5. turn runs of `[^a-z0-9]` into `-`, and strip `-` from both ends
    6. if the result is over 80 chars, take the first 81 and cut at the last `-`
  - `load_highlights` derives `order` and `slug` from `NNN-<slug>.json`. Duplicate orders or slugs are errors.
  - A photo's `file` is resolved against `edition.root`.

- [ ] **Step 6: Run them and watch them pass.** Run: `.venv/bin/pytest tests/test_model.py -q`. Expected: all pass.

- [ ] **Step 7: Commit.** `git add -A && git commit -m "feat: data model, validation and 2025 edition config"`

---

### Task 2: Highlight text extraction

**Files:**
- Create: `ostp_highlights/extract.py` (the reading part)
- Test: `tests/test_extract_text.py`

**Interfaces:**
- Consumes: nothing from Task 1 except `REPO_ROOT`.
- Produces, in `ostp_highlights/extract.py`:
  - `@dataclass RawHighlight(chapter: str, subsection: str, title: str, text: str, page: int, flags: frozenset[str])`. `flags` holds any of `"colon"` (the title ended with ":") and `"sentence_case"` (two or more non-first words of the title start lowercase, ignoring `a an the and or of for to in on at by with from into as via`).
  - `read_highlights(pdf_path: Path) -> list[RawHighlight]`, in report order
  - `body_stream(pdf_path: Path) -> str`: every body-font word of the document, in flow order, joined with the same spacing rules and whitespace-normalized
  - `normalize(s: str) -> str`: collapses whitespace runs to one space and strips
  - `verbatim_errors(raws: list[RawHighlight], stream: str) -> list[str]`: one message per highlight whose `normalize(title + sep + text)` isn't in `stream`. `sep` is the separator found in the PDF.

**Font rules** (measured from the 2025 PDF). Take the font name after the `+`, round sizes to 0.1, and use `page.extract_words(extra_attrs=["fontname", "size"], use_text_flow=True)`:

| Element | Rule |
|---|---|
| Chapter title | `InstrumentSerif-Regular` 26.0 (consecutive words join) |
| Subsection | `InstrumentSerif-Italic` 18.0 with `x0 ≈ 72` and not starting with `“` |
| Pull quote (skip) | `InstrumentSerif-Italic` 18.0 otherwise, plus `InstrumentSerif-Regular` 14.0 attributions |
| "Highlights" heading (skip) | `InstrumentSerif-Regular` 20.0 |
| Running header (skip) | `top < 60` |
| Page number (skip) | `top > 730` |
| Caption (skip) | `InstrumentSans-Italic` 9.0 |
| Title start | `InstrumentSans-Bold` 11.0 at `x0 ≈ 72` when the previous word isn't bold. Following bold words belong to the title. |
| Body | `InstrumentSans-Regular` or `InstrumentSans-Italic` 11.0, `TimesNewRomanPSMT` 11.0 (a non-breaking hyphen), and any word under 8pt (a superscript) |

- **Superscripts** join the previous word with no space, and the next word gets a normal space ("21st Century").
- **Body text** accumulates only while a title is open.
- **Closing a highlight:** a chapter title, a subsection or the "Highlights" heading closes the open highlight. Pull quotes, captions, headers and page numbers don't.
- **Title separator:** strip a trailing `.` or `:` from the title (recording `"colon"`), and a leading `.` or `:` from the text.

- [ ] **Step 1: Write the failing tests** in `tests/test_extract_text.py`:

```python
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
```

- [ ] **Step 2: Run them and watch them fail.** Run: `.venv/bin/pytest tests/test_extract_text.py -q`. Expected: FAIL (`ImportError`).

- [ ] **Step 3: Implement `read_highlights`, `body_stream`, `normalize` and `verbatim_errors`** in `ostp_highlights/extract.py`, following the font rules table above.

- [ ] **Step 4: Run them and watch them pass.** Run: `.venv/bin/pytest tests/test_extract_text.py -q`. Expected: all pass. If a count is off, list the bold runs on the pages involved before changing any rule. The 168 count and the per-chapter numbers were measured from the PDF.

- [ ] **Step 5: Commit.** `git add -A && git commit -m "feat: extract highlight titles and text from the report PDF by font"`

---

### Task 3: Photos, review report and the `extract` command, then run it for 2025

**Files:**
- Modify: `ostp_highlights/extract.py`
- (No `__main__.py`: `extract.py` ends with `if __name__ == "__main__": sys.exit(main())`.)
- Test: `tests/test_extract_cli.py`
- Generated and committed: `editions/2025/highlights/*.json` (168), `editions/2025/photos/*.jpg` (9), `editions/2025/review.md`

**Interfaces:**
- Consumes: from Task 1, `Edition`, `Highlight`, `Photo`, `load_edition`, `slugify`, `write_highlights` and `load_highlights`; from Task 2, `RawHighlight` and `read_highlights`.
- Produces:
  - `@dataclass PageImage(page: int, data: bytes, width: int, height: int, caption: str)`
  - `read_photos(pdf_path: Path) -> list[PageImage]`: the JPEG (`DCTDecode`) images at least 1000px wide, as raw bytes (`img["stream"].get_rawdata()`). `caption` is the page's `InstrumentSans-Italic` 9.0 words joined (`""` if there are none).
  - `assemble(edition: Edition, raws: list[RawHighlight], photos: list[PageImage]) -> list[Highlight]`:
    - `order` is 1..N in report order and `slug` is `slugify(title)`, with `-2`, `-3` on collision.
    - Each photo attaches to the highlight whose title equals `edition.photo_matches[page]`.
    - The photo's `file` is `photos/<slug>.jpg`.
    - If a `photo_matches` title is missing, it raises `ValueError` naming it.
  - `write_review(edition: Edition, raws: list[RawHighlight], highlights: list[Highlight], photos: list[PageImage]) -> Path`. It writes `editions/<year>/review.md` with three sections:
    - a table of counts per chapter and subsection
    - "Photo matches": page, caption and highlight title
    - "Possible sub-items": every title with a flag, and the flag
  - `main(argv: list[str] | None = None) -> int`: `python -m ostp_highlights.extract YEAR [--editions-dir DIR] [--force]`.
    - It reads `<editions-dir>/<YEAR>/report.pdf`, writes the JSON, photos and review, and returns 0.
    - If the `highlights/` folder already has `.json` files and there's no `--force`, it prints `refusing to overwrite N highlight files; re-run with --force` to stderr, returns 1 and changes nothing.

- [ ] **Step 1: Write the failing tests** in `tests/test_extract_cli.py`. The fixture `ed_dir(tmp_path)` copies `editions/2025/edition.json` and `report.pdf` into `tmp_path/2025/` and returns `tmp_path`.

```python
import json
from ostp_highlights.model import FIELDS, REPO_ROOT, load_edition, load_highlights
from ostp_highlights.extract import main, read_photos

def test_read_photos():
    ps = read_photos(REPO_ROOT / "editions/2025/report.pdf")
    assert [p.page for p in ps] == [8, 9, 14, 22, 29, 36, 41, 50, 61]
    assert all(p.data[:2] == b"\xff\xd8" for p in ps)
    cap = {p.page: p.caption for p in ps}
    assert cap[9] == ""
    assert cap[8] == "President Trump signing executive orders at the launch of America's AI Action Plan. (July 23, 2025)"
    assert cap[41] == ("OSTP Director Michael Kratsios delivering remarks at Advanced Air Mobility event "
                       "at the Department of Transportation. (December 17, 2025)")

def test_extract_writes_edition(ed_dir):
    assert main(["2025", "--editions-dir", str(ed_dir)]) == 0
    files = sorted((ed_dir / "2025/highlights").glob("*.json"))
    assert len(files) == 168 and files[0].name == "001-unveiling-americas-ai-action-plan.json"
    data = json.loads(files[0].read_text("utf-8"))
    assert list(data) == list(FIELDS)
    assert data["photo"] == {"file": "photos/unveiling-americas-ai-action-plan.jpg",
                             "caption": "President Trump signing executive orders at the launch of America's AI Action Plan. (July 23, 2025)"}
    assert data["top_ten_rank"] is None and data["year"] == 2025
    assert len(list((ed_dir / "2025/photos").glob("*.jpg"))) == 9
    review = (ed_dir / "2025/review.md").read_text("utf-8")
    assert "Establishing a domestic uranium enrichment capacity" in review and "sentence_case" in review
    assert load_highlights(load_edition(ed_dir / "2025"))  # validates cleanly

def test_refuses_to_overwrite(ed_dir, capsys):
    main(["2025", "--editions-dir", str(ed_dir)])
    f = ed_dir / "2025/highlights/001-unveiling-americas-ai-action-plan.json"
    f.write_text(f.read_text("utf-8").replace('"top_ten_rank": null', '"top_ten_rank": 1'), "utf-8")
    before = f.read_bytes()
    assert main(["2025", "--editions-dir", str(ed_dir)]) == 1
    assert "refusing to overwrite 168 highlight files" in capsys.readouterr().err
    assert f.read_bytes() == before
    assert main(["2025", "--editions-dir", str(ed_dir), "--force"]) == 0
    assert f.read_bytes() != before
```

- [ ] **Step 2: Run them and watch them fail.** Run: `.venv/bin/pytest tests/test_extract_cli.py -q`. Expected: FAIL (`ImportError`).

- [ ] **Step 3: Implement `read_photos`, `assemble`, `write_review` and `main`** in `ostp_highlights/extract.py`.

- [ ] **Step 4: Run them and watch them pass.** Run: `.venv/bin/pytest -q`. Expected: every test in the suite passes.

- [ ] **Step 5: Run the extraction for real.** Run: `.venv/bin/python -m ostp_highlights.extract 2025`. Expected:
  - exit 0
  - `editions/2025/highlights/` holds 168 files
  - `editions/2025/photos/` holds 9 JPEGs
  - `review.md` lists 2 possible sub-items

  Open `review.md` and spot-check three random highlights against the PDF by eye.

- [ ] **Step 6: Commit.** `git add -A && git commit -m "feat: extract command; 2025 highlights, photos and review report"`

---

### Task 4: Build pipeline, images, base template and main page

**Files:**
- Create: `ostp_highlights/images.py`, `ostp_highlights/render.py`, `ostp_highlights/build.py`
- Create: `templates/base.html`, `templates/_squares.html`, `templates/main.html`
- Create: `static/css/site.css`, `static/favicon.svg` (one 28px square, blue, solid, ink outline)
- Test: `tests/test_build_main.py`, plus additions to `tests/conftest.py`

**Interfaces:**
- Consumes: from Task 1, `load_edition`, `load_highlights`, `ValidationError`, `Edition`, `Highlight`, `Chapter`, `COLORS`.
- Produces:
  - `images.make_images(edition: Edition, highlights: list[Highlight], out_dir: Path) -> None` writes:
    - `out_dir/img/sq/<slug>.jpg`: a 64×64 centre crop
    - `out_dir/img/full/<slug>.jpg`: the longest side at most 1400px, never upscaled, JPEG quality 85
  - `render.make_env() -> jinja2.Environment`: a `FileSystemLoader(REPO_ROOT / "templates")` with autoescape on for `.html`
  - `render.first_sentence(text: str) -> str`: ends at the first `.` that is preceded by a lowercase letter, a digit or one of `) ” ’`, and followed by whitespace and then an uppercase letter or `“`. It skips a period after `Inc`, `Jr`, `Dr`, `Mr`, `Ms`, `St`, `No` or `vs`. With no match, it returns the whole text.
  - `render.chapter_groups(edition: Edition, highlights: list[Highlight]) -> list[tuple[Chapter, list[Highlight]]]`: in `edition.chapters` order
  - `build.build(year: int, out_dir: Path | None = None, editions_dir: Path = REPO_ROOT / "editions") -> Path`:
    1. validate first (raising `ValidationError` and leaving any existing `out_dir` untouched)
    2. then replace `out_dir` (default `REPO_ROOT / "site" / str(year)`) with:
       - `index.html`
       - `static/` (copied)
       - `img/`
       - `report.pdf`
    3. return `out_dir`

    Tasks 5 and 6 add their pages inside `build`.
  - `build.main(argv=None) -> int`: `python -m ostp_highlights.build YEAR`. It prints the validation errors one per line and returns 1 on failure.
  - The Jinja macro `squares(groups, root, mini=False, current=None)` in `_squares.html` renders each highlight as:

    `<a class="sq c-{color} {pattern}[ ph][ cur]" href="{root}highlights/{slug}/" aria-label="{title}"[ style="background-image:url('{root}img/sq/{slug}.jpg')"]>`

    then `<span class="rk">{rank}</span>` if ranked, and (when not `mini`) the hover card `<span class="tip">`, holding subsection, "Top Ten · No. n", the title and the `img/sq` image. Columns are `<section class="col">` holding the count, `<div class="stack">` and `<h3 class="clabel">`, all inside `<div class="histo-wrap"><div class="histo">`.
- **Conftest additions:**
  - the session fixture `site_2025(tmp_path_factory) -> Path`, which calls `build(2025, out_dir=tmp/2025)` once
  - the helper `assert_links_resolve(site: Path)`: for every `.html` file, every `href` and `src` that isn't `http`, `#` or `mailto` must resolve relative to that file to an existing file. A path ending in `/` means its `index.html`.

- [ ] **Step 1: Write the failing tests** in `tests/test_build_main.py`:

```python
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
```

The `make_edition` fixture's `edition.json` needs `"pdf": "report.pdf"`. The fixture writes a one-page placeholder PDF (any bytes) so the copy step has a file.

- [ ] **Step 2: Run them and watch them fail.** Run: `.venv/bin/pytest tests/test_build_main.py -q`. Expected: FAIL (`ImportError`).

- [ ] **Step 3: Implement the images, rendering and build modules and the templates.**
  - `base.html`:
    - wordmark with an inline SVG arc (`M1 11 Q125 -9 249 11`, viewBox `0 0 250 12`)
    - navigation: All highlights → `{root}`, Top Ten → `{root}top-ten/`, About → `{root}about/`, Full report (PDF) → `{root}report.pdf`
    - footer: "The White House" and `report_title · published`
  - `main.html`: the hero, using `kick` "2025 · Year One", `h1` = `edition.title`, `summary` and the count. Then the histogram via `squares(...)`, then the legend.
  - `site.css`: port the rules from `docs/mockups/generators/mobile.py`. That covers the site chrome, hero, histogram, squares, overlay, patterns, rank tab, hover card, and the stacked layout under `@container (max-width: 1079px)` on `.histo-wrap { container-type: inline-size }`. Then apply the Global Constraints values.

- [ ] **Step 4: Run them and watch them pass.** Run: `.venv/bin/pytest -q`. Expected: all pass.

- [ ] **Step 5: Look at it.** Run `.venv/bin/python -m ostp_highlights.build 2025 && .venv/bin/python -m http.server -d site/2025 8765`. Take headless Chrome screenshots of `http://localhost:8765/` at 1280 and 390 wide and compare them with `docs/mockups/mobile-tablet-desktop.png`. Expected: 8 columns at 1280, stacked chapter blocks at 390. Stop the server afterwards.

- [ ] **Step 6: Commit.** `git add -A && git commit -m "feat: build pipeline and main page histogram"`

---

### Task 5: Highlight pages

**Files:**
- Create: `templates/highlight.html`
- Modify: `ostp_highlights/build.py` (write `highlights/<slug>/index.html` with `root="../../"`) and `static/css/site.css` (port the highlight-page rules from `docs/mockups/generators/pages.py`)
- Test: `tests/test_build_highlight.py`

**Interfaces:**
- Consumes: from Task 4, `build`, `make_env`, `chapter_groups`, the `squares` macro (with `mini=True, current=slug`), `site_2025` and `assert_links_resolve`.
- Produces: one page per highlight. Previous and next follow global report order, crossing chapter boundaries (decided here; the spec left it open). The first page has no "previous" and the last has no "next".

- [ ] **Step 1: Write the failing tests:**

```python
def test_every_highlight_has_a_page(site_2025):
    assert len(list((site_2025 / "highlights").glob("*/index.html"))) == 168

def test_action_plan_page(site_2025):
    html = (site_2025 / "highlights/unveiling-americas-ai-action-plan/index.html").read_text("utf-8")
    assert "<h1" in html and "Unveiling America’s AI Action Plan" in html
    assert "2025 · Artificial Intelligence · AI Innovation" in html
    assert 'src="../../img/full/unveiling-americas-ai-action-plan.jpg"' in html
    assert 'alt="Unveiling America’s AI Action Plan"' in html
    assert "(July 23, 2025)</figcaption>" in html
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
```

Imports: `re`, plus `build`, `assert_links_resolve`, `REPO_ROOT`, `load_edition` and `load_highlights`.

- [ ] **Step 2: Run them and watch them fail.** Run: `.venv/bin/pytest tests/test_build_highlight.py -q`. Expected: FAIL (the pages are missing).

- [ ] **Step 3: Implement `highlight.html`, the build loop and the CSS.** Layout:
  - **Kicker:** a 16px swatch square, then `year · chapter · subsection`.
  - **Title:** an `h1` in Source Serif 600 at 38px.
  - **Top Ten tag** between two ink rules, if ranked.
  - **Photo:** a `figure`, at most 700px wide, with `alt` set to the title and the caption in a `figcaption`.
  - **Text:** a `<p class="body">` at 19px with line-height 1.6.
  - **Previous / next links.**
  - **Sidebar:** "Where it sits" with the mini histogram: 7px squares, 1px gap, 4px column gap, current square outlined 2px ink. Below a 1168px viewport, the sidebar moves under the text.

- [ ] **Step 4: Run them and watch them pass.** Run: `.venv/bin/pytest -q`. Expected: all pass.

- [ ] **Step 5: Commit.** `git add -A && git commit -m "feat: highlight pages with where-it-sits map and prev/next"`

---

### Task 6: Top Ten page and About page

**Files:**
- Create: `templates/top_ten.html`, `templates/about.html`, `editions/2025/about.html`
- Modify: `ostp_highlights/build.py`, `static/css/site.css` (port the Top Ten rules from `docs/mockups/generators/pages.py`)
- Test: `tests/test_build_pages.py`

**Interfaces:**
- Consumes: from Task 4, `build`, `first_sentence`, `site_2025` and `assert_links_resolve`; from Task 2, `normalize`.
- Produces:
  - `top-ten/index.html` and `about/index.html` (`root="../"`).
  - `build` prints `Top Ten: N of 10 ranks set` to stderr whenever N < 10.
  - The About template wraps `editions/<year>/about.html`, which is a trusted HTML fragment rendered with `|safe`, in `base.html`.

- [ ] **Step 1: Write the failing tests:**

```python
def test_top_ten_empty_state(site_2025):
    html = (site_2025 / "top-ten/index.html").read_text("utf-8")
    assert "No highlights have been ranked yet." in html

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
```

Imports: `html`, `re`, `pdfplumber`, plus `build`, `assert_links_resolve`, `REPO_ROOT` and `normalize`. The Top Ten image uses the title as its `alt`.

- [ ] **Step 2: Run them and watch them fail.** Run: `.venv/bin/pytest tests/test_build_pages.py -q`. Expected: FAIL.

- [ ] **Step 3: Write `editions/2025/about.html`.** It's Claude's draft, for Jon to review, with four sections:
  1. **"About this site":** what it is, in two or three plain sentences.
  2. **"Reading the squares":**
     - one square per highlight, grouped by chapter in report order
     - the three color families with their chapters
     - solid, hatched and dotted fills
     - a photo shows through the color where a highlight has one
     - a numbered corner tab marks the Top Ten
  3. **"The report":** the title, January 2026, 66 pages, and a link to `../report.pdf`.
  4. **"Foreword":** the report's foreword from PDF page 5, verbatim, in `<blockquote class="foreword">` with one `<p>` per paragraph, then the signature lines (Michael J. Kratsios, Assistant to the President for Science and Technology, Director of the Office of Science and Technology Policy).

  No statistics beyond what the report states, and no exclamation marks.

- [ ] **Step 4: Implement `top_ten.html`, `about.html` and the build additions.** Each Top Ten row is `<a class="tt-row" href="../highlights/<slug>/">` holding:
  - `<span class="tt-n">rank</span>`
  - the chapter swatch, chapter and subsection
  - `<span class="tt-t">title</span>`
  - `<span class="tt-x">first_sentence(text)</span>`
  - the `img/full` image cropped to 210×130 with `object-fit: cover`, if there's a photo

- [ ] **Step 5: Run them and watch them pass.** Run: `.venv/bin/pytest -q`. Expected: all pass.

- [ ] **Step 6: Commit.** `git add -A && git commit -m "feat: Top Ten and About pages; draft About copy with verbatim foreword"`

---

### Task 7: README and full verification

**Files:**
- Create: `README.md`. It covers setup (`python3 -m venv .venv`, `pip install -r requirements.txt`), extract, build, preview, adding a new year (the 4 steps from spec §10), and how to set a Top Ten rank or add a photo by editing JSON. It also notes that `site/` is never published until a host is chosen.

- [ ] **Step 1: Run the full suite.** Run: `.venv/bin/pytest -q`. Expected: all pass, with 0 failures.

- [ ] **Step 2: Do a clean build and preview.** Run `rm -rf site && .venv/bin/python -m ostp_highlights.build 2025`. Expected: exit 0 and the stderr line `Top Ten: 0 of 10 ranks set`. Serve it with `.venv/bin/python -m http.server -d site/2025 8765`.

- [ ] **Step 3: Check it visually.** Take headless Chrome screenshots at 390, 760 and 1280 wide of four pages:
  - `/`
  - `/highlights/unveiling-americas-ai-action-plan/`
  - `/top-ten/`
  - `/about/`

  Compare them with `docs/mockups/*.png`. Check that:
  - the hatched and dotted photo squares show the photo through the pattern
  - the hover card appears at 1280
  - nothing overflows horizontally at 390

  Save the screenshots to `docs/screenshots/` and stop the server.

- [ ] **Step 4: Commit.** `git add -A && git commit -m "docs: README and build screenshots"`

- [ ] **Step 5: Hand over Jon's open items** from spec §13, plus:
  - the 2 possible sub-items in `review.md`
  - the About draft to review
  - the Top Ten still unset
