from dataclasses import replace

from PIL import Image, ImageChops

from ostp_highlights.build import build
from ostp_highlights.model import REPO_ROOT, load_edition, load_highlights
from ostp_highlights.share_image import SHARE_SIZE, TITLE_WIDTH, fit_title, share_image


def test_every_2025_highlight_gets_a_preview_image(site_2025):
    files = sorted((site_2025 / "img/share").glob("*.jpg"))
    assert len(files) == len(list((REPO_ROOT / "editions/2025/highlights").glob("*.json")))
    for f in files:
        with Image.open(f) as im:
            assert im.size == SHARE_SIZE and im.mode == "RGB"


def test_the_longest_2025_title_fits_readably():
    hs = load_highlights(load_edition(REPO_ROOT / "editions/2025"))
    size, lines = fit_title(max((h.title for h in hs), key=len), TITLE_WIDTH)
    assert size >= 40 and 1 <= len(lines) <= 5


def test_rank_photo_and_pattern_change_the_image():
    ed = load_edition(REPO_ROOT / "editions/2025")
    hs = load_highlights(ed)
    ch = {c.name: c for c in ed.chapters}
    plain = next(h for h in hs if not h.photo and not h.top_ten_rank)
    base = share_image(ed, plain, ch[plain.chapter])
    ranked = share_image(ed, replace(plain, top_ten_rank=3), ch[plain.chapter])
    assert ImageChops.difference(base, ranked).getbbox() is not None
    photo = next(h for h in hs if h.photo)
    no_photo = replace(photo, photo=None)
    assert ImageChops.difference(share_image(ed, photo, ch[photo.chapter]),
                                 share_image(ed, no_photo, ch[photo.chapter])).getbbox() is not None


def test_a_grayscale_photo_builds(make_edition, tmp_path):
    ed = make_edition([{"year": 2025, "chapter": "Alpha", "subsection": "S", "title": "Grey", "text": "T.",
                        "photo": {"file": "photos/g.png", "caption": ""}, "top_ten_rank": None}])
    (ed.root / "photos").mkdir()
    Image.new("L", (800, 600), 128).save(ed.root / "photos/g.png")
    out = build(2025, out_dir=tmp_path / "o", editions_dir=ed.root.parent)
    with Image.open(out / "img/share/grey.jpg") as im:
        assert im.size == SHARE_SIZE and im.mode == "RGB"


TEXT_RIGHT = 540 + TITLE_WIDTH   # the text column's right edge
WORDMARK_Y = 488                 # top of the wordmark line
VELLUM = (250, 246, 236)


def _clear(img, box):
    """True if the box holds nothing but the vellum background."""
    colors = img.crop(box).getcolors(1)
    return colors is not None and colors[0][1] == VELLUM


def _cards():
    ed = load_edition(REPO_ROOT / "editions/2025")
    ch = {c.name: c for c in ed.chapters}
    return [(ed, h, ch[h.chapter]) for h in load_highlights(ed)]


def test_every_2025_card_keeps_its_text_inside_the_column():
    spilled, crowded = [], []
    for ed, h, ch in _cards():
        img = share_image(ed, h, ch)
        if not _clear(img, (TEXT_RIGHT + 1, 0, SHARE_SIZE[0], SHARE_SIZE[1])):
            spilled.append(h.slug)
        if not _clear(img, (540, WORDMARK_Y - 40, TEXT_RIGHT + 1, WORDMARK_Y)):
            crowded.append(h.slug)
    assert not spilled, f"text runs into the right margin: {spilled}"
    assert not crowded, f"title within 40px of the wordmark: {crowded}"


def test_a_long_chapter_and_edition_name_still_fit():
    ed, h, ch = _cards()[0]
    img = share_image(replace(ed, title="Trump Administration Science & Technology Highlights: Year One"),
                      replace(h, chapter="Advanced Manufacturing, Materials and Industrial Biotechnology"), ch)
    assert _clear(img, (TEXT_RIGHT + 1, 0, SHARE_SIZE[0], SHARE_SIZE[1]))
