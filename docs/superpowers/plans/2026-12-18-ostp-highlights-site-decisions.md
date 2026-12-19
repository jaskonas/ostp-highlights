# Build decisions log: 2026-12-18 plan

The calls made while executing the plan, and the final review's deferred items. Each ruling reads: *what was decided, why, and the cost if wrong.* It was copied from the execution ledger when the work finished.

## Rulings

- Setup: Ruling: isolation = new repo on branch build-site (no worktree) — repo is brand new, only this session touches it, and EnterWorktree cannot attach a repo outside the launch dir — cost if wrong: none (no shared checkout exists)
- Setup: Ruling: .gitignore committed in the initial docs commit on main (plan put it in Task 1 files) — needed so .superpowers/ workspace is ignored from the start — cost if wrong: trivial
- | T4 escaping test | asserts "<b>" not in index.html | Ruling: templates never use <b> (use <strong>/<span>) — the test would otherwise fail on markup, not escaping — cost if wrong: none |
- Task 1: Ruling: added pytest.ini (pythonpath=., testpaths=tests) — plan omitted it; without it pytest cannot import ostp_highlights from tests/ — cost if wrong: none
- Task 2: Ruling: word spacing decided by page geometry (gap < 0.8pt on the same baseline = no space) instead of a superscript special case — pdfplumber splits words at font changes, so a regular '.' after a bold title or a Times hyphen mid-word would otherwise gain a space — cost if wrong: a stray/missing space; the verbatim test would not catch it since body_stream uses the same joiner
- Task 2: Ruling: verbatim_errors tries separators '. ', '.', ': ', ':', ' ' instead of storing the PDF separator on RawHighlight — keeps the RawHighlight signature the plan fixed — cost if wrong: negligible (a title followed by an unusual separator could pass)
- Task 3: Ruling: page 9 photo HAS a caption (InstrumentSans-Italic 9: 'The National Science Foundation Leadership-Class Computing Facility at the Texas Advanced Computing Center (TACC).'); plan test expected '' from faulty recon — corrected the test and spec §6 row; match stays 'Building AI Supercomputers' (no highlight names TACC) — cost if wrong: photo on the wrong highlight page; flagged for Jon in review.md
- Task 3: Ruling: line-end compound hyphens/dashes (40 cases, e.g. '2.5-' / 'gigapixel', 'M-' / '25-34') join the next word with no space, keeping the mark — found by the Step 5 spot-check against pdftotext; spec §6 said there were no line-end hyphens; added test_line_end_hyphens_and_dashes_join_without_space (RED→GREEN) and corrected spec §6 — cost if wrong: an ordinary word hyphenated at a line end would keep a stray hyphen (none exist in 2025)
- Task 3: Ruling: no paragraph splitting in extraction — measured line gaps: every 19-20pt paragraph gap not followed by a bold title is on a chapter intro page (23,28,35,40,49,56,60), so all 168 highlights are one paragraph; templates still split text on blank lines for hand edits — cost if wrong: a future edition with multi-paragraph highlights would be flattened (would need a gap rule)
- Task 4: Ruling: iCloud left 10 'NNN-slug 2.json' conflict copies after Task 3's --force re-extraction (repo lives in iCloud-synced ~/Documents) and they were committed in c2209b6; the build's validator caught them — removed them (8 identical, 2 stale pre-hyphen-fix), made extract --force overwrite in place and delete only stale files, and made the validator name sync-conflict copies; tests test_sync_conflict_copy_is_named_in_the_error and test_force_overwrites_in_place_and_removes_stale_files RED→GREEN — cost if wrong: none; iCloud may still create copies on other edits, which the build now explains
- Task 4: Ruling: first_sentence widened beyond the plan's rule (which rejected "announced X. Then", contradicting the plan's own test): a period (optionally followed by ” or ’) before whitespace + capital or “ ends the sentence unless the word before it is in the abbreviation list, contains a period (U.S., D.C.), or is a single capital after a capitalized word (initials like "J.") — checked on all 168 texts; none cut early — cost if wrong: a Top Ten excerpt ends early or runs long
- Task 4: Ruling: Task 4 adds minimal highlight/top_ten/about templates so test_links_resolve can pass (the plan's Task 4 links to pages Tasks 5–6 create) — no commit has dangling links — cost if wrong: none; Tasks 5–6 replace them under their tests
- Task 4: Ruling: assert_links_resolve also checks CSS url('...') in style attributes and treats an empty href as broken; the home link uses "./" — catches broken square thumbnails — cost if wrong: none
- Task 4: Ruling: the hover card also opens on keyboard focus, and the legend uses <span class="sw"> swatches (not <a class="sq">) so the square count stays 168 — cost if wrong: none
- Task 5: Ruling: the mini map reuses the squares macro but omits the count and chapter label in mini mode, and the mini wrapper is not a size container (so the main page's stacking query can't fold it) — cost if wrong: none
- Task 5: Ruling: prev/next link text is the neighbouring title alone, with the 'Previous'/'Next' label in a sibling span (the plan's test pins the link text) — cost if wrong: none
- Task 6: Ruling: editions/2025/about.html has no HTML comment (its '<!--' would trip the no-'!' test); the draft/review note lives in the README instead — cost if wrong: none
- Task 6: Ruling: the Top Ten dek ('Ten highlights from the N in the report.') shows only when all ten ranks are set; with 1–9 ranks the rows show without it, with 0 the empty-state line shows — avoids a false 'Ten' — cost if wrong: none
- Task 6: Ruling: About copy states only what the report and the site show (no highlight count, no claims beyond 'released in January 2026', '66 pages'); foreword's 4 paragraphs verbatim with signature in a <footer> inside the blockquote — cost if wrong: Jon may want different wording; flagged as a draft for review
- Task 7: Ruling: screenshots taken through an iframe harness (headless Chrome won't size a window below ~500px) and the hover card captured by forcing it open in a scratch copy (headless can't hover); overflow at 390 measured in the DOM (scrollWidth == clientWidth == 390 on all four pages) — two detail crops added to docs/screenshots — cost if wrong: none
- Final: Ruling: review.md has no photo-match confidence column (spec §6) — confidence lives only in the spec's table; adding it needs a new edition.json field, and review.md already asks Jon to check every pairing — cost if wrong: Jon must look up which matches were guesses in the spec (p9, p29, p50)
- Final: Ruling: opening the built site from disk (file://) shows folder listings for /slug/ links — kept clean folder URLs for real hosting; README corrected to say preview through a server — cost if wrong: someone double-clicking index.html sees listings
- Final: Ruling: (declined) 7px mini-map squares are small touch targets — spec chose them; every highlight is also reachable from the main page and prev/next — cost if wrong: fiddly taps on phones
- Final: Ruling: (declined) USWDS/National Design Studio review/host choice — spec non-goals — cost if wrong: none now
- Final: Ruling: (declined) hosts that don't serve index.html for folder URLs (e.g. bare S3) — hosting undecided; revisit when chosen — cost if wrong: 404s on such a host
- Final: Ruling: (declined) whether "guess"/"likely" photo matches are right, and merging the 2 flagged sub-items — Jon's calls (spec §13) — cost if wrong: a photo or entry in the wrong place until Jon decides
- Final: Ruling: (declined) path traversal via photo.file/edition.pdf — single-author trusted local data — cost if wrong: none in practice
- Final: Ruling: (declined) report typos ("20205" in the PDF) and tone in the verbatim foreword — spec requires verbatim — cost if wrong: none
- Final: Ruling: (declined) iCloud sync churn from rebuilding site/ inside synced Documents — environmental; site/ is gitignored — cost if wrong: sync noise
- Final: Ruling: (declined) usage rights for White House photos — outside code review; flag to Jon — cost if wrong: rights question before publishing
- Final: Ruling: (declined) ~65s test runtime — acceptable — cost if wrong: slower runs

## Final review fixes

- Final: fixed build --out replacing any existing folder (could delete the repo) — check_out_dir + .ostp-highlights-build marker; tests test_build_refuses_to_replace_a_folder_it_did_not_make, test_output_guard_refuses_repo_home_and_editions RED→GREEN, suite 67/67
- Final: fixed site folder created 0700 by mkdtemp (403 when copied to a web host) — chmod 0755; test_built_site_is_readable_by_a_web_server RED→GREEN, suite 67/67
- Final: fixed tracebacks instead of named errors (wrong types, non-UTF-8 file, unreadable photo, caption null, broken/missing edition.json, duplicate chapters or color+pattern, missing PDF reported alone; extract on a missing year) — tests test_wrong_types_are_named_errors_not_crashes, test_file_that_is_not_utf8_is_named, test_photo_that_is_not_an_image_is_named, test_edition_json_problems_are_named, test_edition_json_that_is_not_json_or_missing_is_named, test_missing_report_is_listed_with_highlight_errors, test_extract_names_a_missing_edition RED→GREEN, suite 67/67
- Final: fixed tests that failed once Jon sets a Top Ten rank or adds a photo — RED shown by simulating those edits (test_main_page, test_top_ten_empty_state failed), GREEN with and without the edits, suite 67/67
- Final: fixed verbatim check never covering the committed JSON (and verbatim_errors crashed on saved entries) — tests/test_data_2025.py test_committed_titles_and_text_are_verbatim + test_every_word_is_spelled_as_in_the_pdf (reviewer's independent PDF-character check) RED (with a temporarily corrupted entry)→GREEN, suite 67/67
- Final: fixed review.md missing spec §6's short/empty-text list, "couldn't place", and table-of-contents cross-check — toc_entries + "Check these" section; tests test_toc_entries_cover_every_heading, test_review_lists_things_to_check, 'Nothing to check.' for 2025 RED→GREEN, suite 67/67

## Deferred minors (not fixed, for Jon to decide)

- empty/missing highlights folder builds a "0 highlights" site; missing about.html builds a blank About page (should warn/fail)
- title detection could misfire on a bold word wrapping to a line start in a future edition; add a paragraph-gap (≥19pt) condition and synthetic tests before 2026
- "Hover or tab to read its title" shows at ~1080–1167px desktop widths where cards are hidden
- Top Ten page title is "Top Ten"; spec §8.3 says "The Top Ten"
- accessibility polish — Top Ten image alt repeats the link title (alt=""), square aria-labels omit the rank, main page heading jumps h1→h3
- Top Ten loads 1400px images into 210×130 slots; highlight <img> lacks width/height (layout shift)
- README doesn't say extract --force also deletes hand-added highlight files
- the about.html "!" test checks raw source (forced dropping the HTML comment); link test duplicated 3×; extraction runs ~5× per session; "one chapters" pluralisation

## Pre-flight interface check

| Tasks | Produces → consumes | Found |
|---|---|---|
| T1→T3 | Edition/Highlight/Photo, slugify, write_highlights, load_highlights → assemble/main | OK; photos must be written before load_highlights validates them |
| T2→T3 | RawHighlight, read_highlights → assemble/write_review | OK |
| T1→T4/5/6 | make_edition (tmp/editions/2025, placeholder report.pdf) → build tests via editions_dir=ed.root.parent | OK after plan self-review fix |
| T4→T5 | squares macro (mini, current), root → highlight page | Highlight-page kicker swatch must be a <span>, not <a class="sq">, or the 168-square count breaks |
| T4→T6 | first_sentence, build → top ten; T2 normalize → foreword test | OK; Top Ten swatch also a <span> |
| T4 escaping test | asserts "<b>" not in index.html | Ruling: templates never use <b> (use <strong>/<span>) — the test would otherwise fail on markup, not escaping — cost if wrong: none |
