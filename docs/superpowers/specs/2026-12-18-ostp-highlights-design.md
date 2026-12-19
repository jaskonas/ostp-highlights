# OSTP Science & Technology Highlights site: design

Date: 2026-12-18 · Status: draft for review

Decisions are marked **(decided)** when Jon made them in the brainstorm and **(my call)** when Claude proposed them and they stood; "my call" items are open to correction. Anything under "Left to the builder" is the builder's to settle.

## 1. Intent

A website that presents OSTP's annual science and technology highlights report in the OSTP brand. It launches with the 2025 edition (the report *Trump Administration Science & Technology Highlights: Year One*, January 2026, 66 pages) and gets a 2026 edition when that report comes out. **(decided)**

Every highlight in the report becomes its own page and its own square on a histogram-like main page, so a reader can see the year's work at a glance and open any single win.

Purpose and audience were not stated. Working assumption **(my call)**: a working site Jon can show people, built so it could later move to an official host. That is why this round skips the USWDS conversion and a formal accessibility audit (see Non-goals).

## 2. Sources

- **Content:** the 2025 report PDF, `~/Downloads/WHOSTP-2025-Wins.pdf` (also at https://www.whitehouse.gov/wp-content/uploads/2026/01/WHOSTP-2025-Wins.pdf). It has a foreword, eight chapters, 34 subsections, **168 highlights** and nine photographs. The 168 comes from counting bold run-in titles; per chapter it is:

  | Chapter | Highlights |
  |---|---|
  | AI | 52 |
  | Quantum | 14 |
  | Nuclear | 17 |
  | Biotechnology & Health | 12 |
  | Transportation | 29 |
  | Space | 19 |
  | Spectrum & 6G | 11 |
  | Manufacturing & Materials | 14 |

  The brainstorm's "about 156" came from a rougher parse.
- **Brand:** the OSTP Brand System v0.1, a Claude artifact ("OSTP Brand System", slug `f60d4ebc-b9bb-404e-a061-c5452dac9283`). It holds `project/README.md` (rules), `project/tokens.json`, the woff2 fonts and the logo files. There are one-pager PDFs in `~/Documents/SciTech/` (`OSTP-Brand-Kit-One-Pager-v4.pdf`). Jon sometimes calls this "the SciHub branding."
- **Mockups** from the brainstorm are saved as screenshots in `docs/mockups/`:
  - `primary-color-options.png`: the color options; A was chosen
  - `main-page.png`: an earlier pass, before the 0.8 overlay and the caption-matched photos
  - `translucent-0.8-vs-0.7.png`: 0.8 was chosen
  - `highlight-page.png` and `highlight-and-top-ten.png`
  - `mobile-tablet-desktop.png`

  The Python scripts that generated them are in `docs/mockups/generators/`. They're mockup-quality: the title parsing in them is the unreliable kind that section 6 replaces.

## 3. Goals, non-goals, anti-goals

**Goals**
- Every highlight in the report, with its text word for word, as its own page. **(decided)**
- A main page with a histogram of squares, one square per highlight, grouped by chapter. **(decided)**
- A Top Ten page, an About page and a direct link to the report PDF. **(decided)**
- One JSON entry per highlight, the single source from which every page is built. **(decided)**
- A separate, standalone site for each year: 2025 now and 2026 later, from the same code. **(decided)**
- It works on phones: the histogram stacks by chapter below its minimum width. **(decided)**

**Non-goals (this round)**
- A combined multi-year view. The `year` field exists so one can be built later. **(decided)**
- Search, filters, tags or chapter landing pages.
- An editing interface. Editing means editing the JSON files.
- Converting to USWDS, a formal Section 508 audit, and National Design Studio review. All of these are needed before any official external use (brand README: "Federal first").
- Choosing a host and publishing (see section 11).
- The report's chapter introductions and pull quotes. They are not highlights and don't appear on the site, except the foreword, which goes on About (section 8.4).

**Anti-goals (a failure even if it works)**
- Paraphrased, shortened or "improved" report text. Highlight text is the report's, verbatim.
- Unsourced numbers, hype words, exclamation marks or emoji in site copy (brand voice rules).
- Electoral framing anywhere ("on the ballot", campaign years as stakes). The brand pitch rules forbid it on anything bearing the OSTP name.
- Using the Arnell *Science: A New Golden Age* lockup as the site's logo. It reads "Summit" and is an event mark (brand README).
- Making anything publicly reachable before Jon decides. The brand kit is marked Draft/Deliberative.

## 4. Approaches considered

1. **Small Python build (chosen, decided).** A script reads the JSON entries, fills four Jinja2 templates and writes a static site per year. Chosen because the PDF extraction has to be Python anyway (Python's PDF libraries expose font weight, which is how the bold run-in titles are found). That keeps the project in one language with a handful of libraries, and the output is plain files any host can serve.
2. **Eleventy (11ty).** Built for "data files → pages", with one-page-per-entry pagination and a live-reload preview built in. Rejected because it adds a second toolchain (Node) next to the Python extraction, for four templates.
3. **Jekyll** (what Jon's personal site uses). Rejected because a page per data entry needs a generator plugin that GitHub Pages won't run, and Jon's Ruby setup already has build quirks.

## 5. Data

### 5.1 Highlight entry (decided)

One JSON file per highlight, with exactly these seven fields:

```json
{
  "year": 2025,
  "chapter": "Artificial Intelligence",
  "subsection": "AI Innovation",
  "title": "Unveiling America’s AI Action Plan",
  "text": "On July 23, 2025, the White House released “Winning the AI Race: America’s AI Action Plan,” which synthesized a whole-of-government strategy … and investing in a skilled AI workforce.",
  "photo": {
    "file": "photos/ai-action-plan-signing.jpg",
    "caption": "President Trump signing executive orders at the launch of America's AI Action Plan. (July 23, 2025)"
  },
  "top_ten_rank": 1
}
```

- `year`: integer.
- `chapter`, `subsection`: strings matching the report's headings exactly. `chapter` must be one of the chapters in the edition config (5.2).
- `title`: the report's bold run-in title, without its final period. The report's typography is kept (curly quotes and apostrophes).
- `text`: the report's paragraph, verbatim, without the run-in title. If a highlight runs to more than one paragraph, paragraphs are separated by a blank line (`\n\n`). **(my call)**
- `photo`: `null`, or an object with `file` (a path relative to the edition folder) and `caption` (the report's caption, or `""` when the photo has none). **(decided)**
- `top_ten_rank`: `null` or an integer 1–10. Ranks are unique within a year. Jon picks the Top Ten. **(decided)**

No other fields. Order, page addresses and alt text are derived:
- **Order** comes from the file name's numeric prefix, which follows the report's order (`001-…`, `002-…`). **(my call)**
- **Page address** comes from the title, as the file name without its prefix (`unveiling-americas-ai-action-plan`). **(my call)**
- **Photo alt text** is the title. **(my call)**

### 5.2 Edition config (my call)

One `edition.json` per year holds what belongs to the report, not to any one highlight:
- the report title and short label ("Year One")
- the publication month
- the PDF file name and page count
- the main-page summary line
- the chapters in report order, each with its color family and pattern (section 7)
- for extraction only, `photo_matches`: the report page each photo is on, mapped to the title of the highlight it belongs to (section 6)

A 2026 report that renames, adds or drops chapters only changes this file. Three colors × three patterns give nine combinations, enough for up to nine chapters. More than nine needs a new rule (flag it to Jon).

### 5.3 Layout (my call)

```
ostp-highlights/
  editions/2025/
    edition.json
    about.html              # About page body (section 8.4)
    report.pdf              # the report, linked directly
    highlights/001-unveiling-americas-ai-action-plan.json …
    photos/…                # full-size photos from the report (and any Jon adds)
  templates/                # base, main, highlight, top-ten, about (Jinja2)
  static/                   # CSS, brand fonts (woff2, SIL OFL), favicon
  ostp_highlights/          # Python package: model.py, extract.py, images.py, render.py, build.py
                            #   python -m ostp_highlights.extract 2025  → editions/2025/highlights, photos, review.md
                            #   python -m ostp_highlights.build 2025    → site/2025/
  tests/
  docs/                     # this spec, mockups
  site/2025/                # build output (not committed)
```

## 6. Extraction (PDF → JSON), once per year

A one-time step per edition. After it runs and Jon has reviewed the result, the JSON files are the source of truth and get edited by hand.

- **Titles:** find each highlight by its **bold run-in title** at the start of a paragraph, using the PDF's font information. Don't detect titles from the shape of a text line. The brainstorm's quick parse did that and misfired: it read "Moon by 2030." (the end of a sentence) and "Beautiful Bill." as titles.
- **Chapters and subsections:** from the report's headings. Cross-check them against the table of contents.
- **Text:** take it verbatim. Strip:
  - running headers ("TRUMP ADMINISTRATION SCIENCE & TECHNOLOGY HIGHLIGHTS: YEAR ONE")
  - page numbers
  - photo captions, which sit in the middle of text in the extracted flow
  - pull quotes
  - the "Highlights" heading

  Keep the report's punctuation. The report never breaks an ordinary word across lines, so hyphens are never removed. It does break about 40 compound words and dashes at a line end (“first-” / “ever”, “days—” / “for”): those join the next word with no space and keep their mark (“first-ever”). A dash standing alone (“Station – Kennedy”) keeps its spaces. Superscripts (6.5pt, as in "21st") attach to the word before them.
- **Font rules** (measured with pdfplumber):

  | Element | Font and size |
  |---|---|
  | chapter title | InstrumentSerif-Regular 26 |
  | "Highlights" | InstrumentSerif-Regular 20 |
  | subsection | InstrumentSerif-Italic 18 at the left margin (x0 = 72) |
  | pull quote | InstrumentSerif-Italic 18, indented and opening with “ |
  | pull-quote attribution | InstrumentSerif-Regular 14 |
  | running header | InstrumentSerif-Regular 12, top ≈ 46 |
  | page number | top ≈ 745 |
  | highlight title | InstrumentSans-Bold 11, starting at x0 = 72 |
  | body | InstrumentSans-Regular or Italic 11 |
  | caption | InstrumentSans-Italic 9 |

  A title's trailing "." or ":" is dropped, whether it is set in bold or regular type.
- **Possible sub-items:** one bold title ends with a colon and introduces a list ("Building a Domestic Nuclear Fuel Supply for Advanced Nuclear Reactors:"). It's followed by a sentence-case bold item ("Establishing a domestic uranium enrichment capacity"). The extractor keeps every bold title as its own highlight but lists both kinds in the review report for Jon to merge or keep.
- **Photos:** extract all nine at full resolution. Match each to its highlight **by caption content**, not by page. The match is recorded in `edition.json` → `photo_matches` and applied by the extractor. The photo on page 8 sits next to the Genesis Mission text but shows the AI Action Plan signing. Matching from the brainstorm, to be confirmed by Jon:

  | Photo (page) | Highlight | Confidence |
  |---|---|---|
  | p8, AI Action Plan signing | Unveiling America’s AI Action Plan | sure (caption) |
  | p9, “The National Science Foundation Leadership-Class Computing Facility at the Texas Advanced Computing Center (TACC).” | Building AI Supercomputers | guess (no highlight names TACC; closest topic) |
  | p14, Pennsylvania Energy and Innovation Summit | Incentivizing AI Infrastructure Buildout | caption names it |
  | p22, First Lady at Camp Lejeune | Launching Fostering the Future Together | likely |
  | p29, nuclear executive orders signing | Enabling a Nuclear Renaissance | guess (several nuclear EOs signed that day) |
  | p36, pediatric cancer EO | Unlocking Cures for Pediatric Cancer | likely |
  | p41, Kratsios at Advanced Air Mobility event | Setting a Bold, Decade-Long Course for American Leadership in Advanced Air Mobility | likely |
  | p50, Ensuring American Space Superiority EO | Enabling a Meaningful and Sustained Presence on the Moon | guess |
  | p61, U.S. Steel Mon Valley Works | Advancing Manufacturing Innovation | caption names it |

- **Review report:** the extractor writes a review report for Jon. It lists counts per chapter and subsection, entries with very short or empty text, every photo match with its confidence, and anything it couldn't place.
- **Verbatim check (automated, also in the tests):** every entry's `title` and `text`, whitespace-normalized, must occur in the PDF's text. A failure is a bug, not a warning.
- **Ranks:** extraction leaves every `top_ten_rank` null.

## 7. Visual system

Brand defaults apply everywhere except the deliberate departures below.

- **Brand defaults:**
  - grounds: `vellum` #FAF6EC
  - text: `ink` #0E1A2B
  - muted text: `slate` #4B5568
  - hairlines: `linen` #E6DDC6
  - accent kicker: `bronze` #8C6A1E
  - the horizon-rule arc: `antique-gold` #C9A55A, 1.2px, rise 8% of its width, once per page, under the wordmark
- **Type:**
  - Cinzel 600: capitals, short strings only (wordmark, page titles, rank numerals)
  - Source Serif 4: reading text and highlight titles
  - Public Sans: labels, navigation, counts, with tabular figures
- **No shadows.** Rules and grounds only.
- **Identity:** Tier I. "Office of Science and Technology Policy" set in Cinzel capitals in `navy` #1F3A60, with the arc beneath. No Arnell lockup and no EOP seal.

**Histogram squares (decided: pure primaries, translucent 0.8).** This departs from two brand rules, and Jon chose it knowingly: the brand avoids a red/blue pair, and it keeps gold to about 10% of a page (yellow squares are about 16% here).

- **Colors:** red #D52B1E, yellow #F2C200, blue #1F4E9F.
- **Square:** 28×28px with a 1px `ink` outline and a 3px gap.
- **Overlay:** each square's chapter color and pattern sit as one layer at **opacity 0.8**:
  - on plain squares, over `vellum`
  - on photo squares, over the photo (cover-cropped)
- **Patterns:** solid, hatched (45°, about 2.6px stripes on a 6px pitch), dotted (about 2px dots on a 6.5px grid).
- **Chapter mapping (my call, decided in substance):** each color covers a family of chapters, and the pattern tells chapters apart within a family.

  | Chapter | Color | Pattern |
  |---|---|---|
  | Artificial Intelligence | blue | solid |
  | Quantum Technology | blue | hatched |
  | Space | blue | dotted |
  | Biotechnology & Health | red | solid |
  | Advanced Transportation | red | hatched |
  | Advanced Manufacturing and Materials | red | dotted |
  | Nuclear Technologies | yellow | solid |
  | Spectrum and 6G | yellow | hatched |

- **Top Ten marker:** a 12px `ink` tab in the square's top-left corner with the rank in 8.5px Public Sans `vellum`. It doesn't cover the photo. **(my call, shown and accepted)**

## 8. Pages

All pages share:
- **Header:** the wordmark with the arc, plus navigation (All highlights · Top Ten · About · Full report (PDF)).
- **Footer:** "The White House", plus the report title and month.

The PDF link opens `report.pdf` from the site.

### 8.1 Main page (decided; layout my call, shown and accepted)
- **Hero:**
  - a kicker ("2025 · Year One")
  - the title in Cinzel ("Science & Technology Highlights")
  - a one-line summary from the foreword ("Wins throughout the national science and technology ecosystem during the first year of the second Trump Administration.")
  - the count of highlights
- **Histogram:** one column per chapter in report order.
  - Each column is 4 squares wide. Squares fill **bottom-up**, left to right, in report order.
  - The count sits above each column, and the chapter name sits below it on its own rule.
- **Legend:** the three color families with their patterns, plus the Top Ten tab.
- **Each square is a link** to its highlight page, with the title as its accessible name.
- **On hover or keyboard focus,** a card shows the subsection, the "Top Ten · No. n" tag if ranked, the title and the photo if there is one.
- **Responsive (decided):** the switch is based on the histogram's own width (CSS container query), not the screen's.
  - **Minimum width:** 8 columns × 121px plus 7 gaps of 16px, about 1,080px.
  - **Below that,** each chapter becomes a full-width block: the chapter name with its count on the right, then its squares flowing left to right, top to bottom, in report order.
  - No hover cards; a tap goes straight to the highlight page.
  - The header stacks (wordmark wraps, links below) and the title shrinks.

### 8.2 Highlight page (shown and accepted)
- **Top of the page:**
  - a kicker with a 16px swatch square in the chapter's color and pattern, then "2025 · Chapter · Subsection"
  - the title in Source Serif 600
  - "Top Ten · No. n" between two rules, if ranked
- **Photo** at full width of the text column (max about 700px), with its caption below in Public Sans.
- **Text** in Source Serif at reading size (about 19px, line-height 1.6, measure about 680px).
- **Previous / next** links to neighbouring highlights in report order.
- **"Where it sits" sidebar (my call):**
  - a small copy of the main histogram (7px squares), with this highlight's square outlined
  - every square links to its page
  - it uses the same stacking rule as the main histogram
  - on narrow screens the sidebar moves below the text

### 8.3 Top Ten page (shown and accepted)
- Kicker, title "The Top Ten" and a one-line summary.
- Then ten rows, by rank. Each row has:
  - a large Cinzel numeral
  - the chapter label with its swatch and the subsection
  - the title
  - the text's first sentence, derived from `text` at build time
  - the photo (210×130, cover-cropped) if there is one
- Each row links to the highlight page.
- If fewer than ten ranks are set, show those that are and have the build warn.

### 8.4 About page (my call)
Claude drafts it in `about.html` for Jon to edit. It covers:
- what the site is
- that it presents the January 2026 report, with a link to the PDF
- how to read the squares (color families, patterns, photos, Top Ten tabs)
- the report's foreword by Director Michael Kratsios, verbatim and attributed

No new claims or statistics.

## 9. Build

- `python -m ostp_highlights.build 2025` validates the edition and fails on any error:
  - a missing field or a field not listed in 5.1
  - an unknown chapter
  - duplicate addresses
  - ranks that are duplicated or outside 1–10
  - a missing photo file

  It then renders the four page types and copies the static assets and `report.pdf`. It writes square-sized thumbnails (about 2× the display size) and page-sized photos with Pillow. The output goes to `site/2025/`, a standalone site that works when served from any path.
- **Preview:** `python -m http.server -d site/2025`.
- **Libraries:** Jinja2, Pillow, and pdfplumber (or pypdf / Poppler `pdfimages` for photo bytes). All are permissively licensed. Avoid PyMuPDF (AGPL).
- **Tests:**
  - the verbatim check
  - schema validation
  - a build of the 2025 edition that checks every highlight has a page and a square
  - 168 entries across the eight chapters, with the per-chapter counts in section 2

## 10. Years

Each year is a separate site, built separately into `site/<year>/`. **(decided)** There's no year switch and no cross-links between editions for now. When 2026 arrives:
1. Add `editions/2026/` with its `edition.json`, `report.pdf` and photos.
2. Run extraction and review.
3. Have Jon pick the Top Ten.
4. Build.

The `year` field is there so a later combined view can read every edition's entries.

## 11. Hosting and status

Not decided. The output is plain static files, so it doesn't constrain the build. Keep previews on Jon's machine until Jon chooses. GitHub Pages sites are public, and the brand kit is marked Draft/Deliberative. Don't publish the site to a public or shareable URL as part of this work.

## 12. Left to the builder

- **Slug rules:** transliterate curly quotes and ampersands; numeric suffix on collision.
- **CSS structure:** one stylesheet is fine.
- **Thumbnail sizes and JPEG quality.**
- Whether previous/next crosses chapter boundaries.
- **Favicon:** a single square in blue, solid.
- The exact wording of the legend and hover cards.
- How to express the patterns, as CSS gradients or SVG.
- The test framework (pytest is fine).

## 13. Open items for Jon

1. Pick the Top Ten (ranks 1–10). The brainstorm used placeholders.
2. Confirm the photo matches marked "guess" or "likely" in section 6.
3. Review the drafted About page.
4. Optionally add photos beyond the report's nine. Any highlight can carry one.
5. Decide on hosting when ready.
