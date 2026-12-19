import json
from ostp_highlights.model import FIELDS, REPO_ROOT, load_edition, load_highlights
from ostp_highlights.extract import main, read_photos
import shutil

import pytest


@pytest.fixture
def ed_dir(tmp_path):
    (tmp_path / "2025").mkdir()
    for name in ("edition.json", "report.pdf"):
        shutil.copy(REPO_ROOT / "editions/2025" / name, tmp_path / "2025" / name)
    return tmp_path


def test_read_photos():
    ps = read_photos(REPO_ROOT / "editions/2025/report.pdf")
    assert [p.page for p in ps] == [8, 9, 14, 22, 29, 36, 41, 50, 61]
    assert all(p.data[:2] == b"\xff\xd8" for p in ps)
    cap = {p.page: p.caption for p in ps}
    assert cap[9] == ("The National Science Foundation Leadership-Class Computing Facility at the "
                      "Texas Advanced Computing Center (TACC).")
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


def test_force_overwrites_in_place_and_removes_stale_files(ed_dir):
    import os
    main(["2025", "--editions-dir", str(ed_dir)])
    folder = ed_dir / "2025/highlights"
    kept = folder / "001-unveiling-americas-ai-action-plan.json"
    inode = os.stat(kept).st_ino
    (folder / "999-stale-highlight.json").write_text("{}", "utf-8")
    assert main(["2025", "--editions-dir", str(ed_dir), "--force"]) == 0
    assert os.stat(kept).st_ino == inode          # rewritten in place, not deleted and recreated
    assert not (folder / "999-stale-highlight.json").exists()
    assert len(list(folder.glob("*.json"))) == 168
