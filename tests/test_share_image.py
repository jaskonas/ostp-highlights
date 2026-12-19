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
