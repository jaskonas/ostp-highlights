# OSTP Science & Technology Highlights

A small static site for OSTP's annual *Science & Technology Highlights* report, in the OSTP brand.
Each highlight in the report is one JSON file, and a short Python build turns those files into:

- a main page with a histogram of squares, one per highlight, grouped by chapter
- one page per highlight
- a Top Ten page
- an About page
- a link to the report PDF

Each year is a separate site. The 2025 edition is the January 2026 report *Trump Administration
Science & Technology Highlights: Year One* (168 highlights in eight chapters).

> **Published** at https://www.jaskonas.com/ostp-highlights/ by GitHub Pages, on every push to
> `main` (see [Publishing](#publishing)). The brand kit it follows is a Draft/Deliberative document.
> `site/` itself is never committed.

Design: `docs/superpowers/specs/2026-12-18-ostp-highlights-design.md` · Plan:
`docs/superpowers/plans/2026-12-18-ostp-highlights-site.md` · Screenshots: `docs/screenshots/`.

## Setup

Python 3.12 or later.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Build and preview

```sh
.venv/bin/python -m ostp_highlights.build 2025      # writes site/2025/
.venv/bin/python -m http.server -d site/2025 8765   # then open http://localhost:8765/
```

The build checks every highlight file first. If anything is wrong it lists every problem, names the
file, writes nothing, and leaves the last good `site/2025/` in place. It also reminds you how many
Top Ten ranks are set (`Top Ten: 0 of 10 ranks set`).

All links are relative, so `site/2025/` works on any web server and under any path, as is. Preview it
through a server as above: opened straight from disk (`file://`), links to a page's folder show a
folder listing instead of the page.

`--out <folder>` builds somewhere else. The build only ever replaces a folder it made itself (each build
holds a `.ostp-highlights-build` marker). It refuses a non-empty folder it didn't make, and it refuses
the project, the editions and your home folder.

## Publishing

`.github/workflows/pages.yml` publishes the 2025 site with GitHub Pages. On every push to `main`, or
a manual run from the repo's Actions tab, it installs the pinned packages, runs the tests, builds
`site/2025/` and deploys it. If a test or the build fails, nothing is deployed and the last good site
stays up; the failed run in the Actions tab lists the problems.

- Address: https://www.jaskonas.com/ostp-highlights/. The custom domain comes from the
  `jaskonas.github.io` site, which GitHub applies to every project site on the account;
  https://jaskonas.github.io/ostp-highlights/ redirects there.
- Editing online: change a highlight file in GitHub's editor and commit it to `main`. The site
  updates a few minutes later.
- A new year: the workflow builds only 2025. Publishing both years means building each into its own
  folder (for example `site/all/2025/` and `site/all/2026/`) and uploading the parent.

## Tests

```sh
.venv/bin/pytest -q
```

The tests read the real report and check the 2025 data. For example:
- 168 highlights, with the right count in each chapter
- titles and text are word for word from the PDF
- no caption or page number leaks into the text
- every link in the built site resolves
- the About page's foreword matches page 5 of the report

## Editing highlights

Each highlight is `editions/<year>/highlights/NNN-<slug>.json`. `NNN` is its place in the report, and
`<slug>` is its web address (`/highlights/<slug>/`). A file holds exactly these keys:

```json
{
  "year": 2025,
  "chapter": "Artificial Intelligence",
  "subsection": "AI Innovation",
  "title": "Unveiling America’s AI Action Plan",
  "text": "On July 23, 2025, the White House released …",
  "photo": {"file": "photos/unveiling-americas-ai-action-plan.jpg", "caption": "President Trump …"},
  "top_ten_rank": null
}
```

- **Set a Top Ten rank:** change `"top_ten_rank": null` to a number from 1 to 10. Each number may
  be used once a year.
- **Add a photo:** put a JPEG in `editions/<year>/photos/` and set
  `"photo": {"file": "photos/<name>.jpg", "caption": ""}`. The caption may be empty. The build makes the web sizes.
- **Paragraphs:** separate paragraphs in `text` with a blank line (`\n\n`).
- **Keep the report's words.** The title and text are the report's own wording. Fix extraction
  mistakes, but don't rewrite.

Chapter names, colors and patterns are in `editions/<year>/edition.json`. The About page's text is
`editions/<year>/about.html`, an HTML fragment you can edit freely. It is Claude's draft, for review.
Its foreword must stay word for word, because a test checks it against the PDF.

**iCloud note.** This folder lives in iCloud-synced Documents. If iCloud makes a conflict copy such
as `012-some-title 2.json`, the build stops and names it. Compare it with the original, then delete one.

## Choosing the Top Ten

```sh
.venv/bin/python -m ostp_highlights.rank 2025
```

This opens a full-screen list in the terminal. The first ten are the Top Ten, above a line. The list
starts with any highlights already ranked, then the candidates in
`editions/2025/top-ten-candidates.txt` (twenty, in a suggested order, each with a one-line reason).

| Key | Does |
|---|---|
| ↑ ↓ (or j k) | move through the list |
| space | pick up the highlight; ↑ ↓ then carry it; space again puts it down |
| 1–9, 0 | send the highlight to rank 1–9, or 10 |
| enter | read its full text |
| / | add a highlight that isn't listed, by part of its title |
| s | save: write the ranks into the highlight files, and clear any others |
| q | quit (it asks first if the Top Ten shown isn't saved) |

Saving changes only the files whose rank changed. Commit them and push to `main` to publish. Without
the full screen:

```sh
.venv/bin/python -m ostp_highlights.rank 2025 --show            # print the current Top Ten
.venv/bin/python -m ostp_highlights.rank 2025 --set 1 6 68 24   # rank by highlight number, in order
.venv/bin/python -m ostp_highlights.rank 2025 --clear           # remove every rank
```

## Extracting a report

```sh
.venv/bin/python -m ostp_highlights.extract 2025
```

The extractor reads `editions/<year>/report.pdf` and writes:
- `highlights/*.json`
- `photos/*.jpg`, the report's photos, attached using the `photo_matches` table in `edition.json`
- `review.md`, which starts with a "Check these" list:
  - short or empty texts
  - highlights it couldn't place under a heading
  - headings that disagree with the report's table of contents
  - photos it didn't attach

  Then it lists the counts, the photo matches, and possible sub-items.

It finds headings, titles, text and captions by the fonts the report uses (see the spec, section 6).

It refuses to run if highlight files already exist, so hand edits can't be lost by accident. Add
`--force` to overwrite them, which also resets any Top Ten ranks and photo changes.

## Adding a new year

1. Create `editions/<year>/` with an `edition.json` (copy 2025's and change the title, label, date,
   pages, summary, chapters and `photo_matches`) and the report as `report.pdf`.
2. Run `python -m ostp_highlights.extract <year>`. Read `review.md`, and compare a few highlights
   with the PDF. A new report's layout may need the font rules in `ostp_highlights/extract.py` adjusted.
3. Pick the Top Ten by setting `top_ten_rank` in ten files.
4. Run `python -m ostp_highlights.build <year>` to get `site/<year>/`.

## Layout

```
editions/<year>/    edition.json, report.pdf, highlights/, photos/, about.html, review.md
ostp_highlights/    model.py (data + validation), extract.py, images.py, render.py, build.py
templates/          Jinja2 page templates
static/             site.css, self-hosted brand fonts, favicon
tests/              pytest suite
docs/               design spec, plan, mockups, screenshots
site/<year>/        build output (not committed)
```
