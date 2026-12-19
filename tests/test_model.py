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


def test_sync_conflict_copy_is_named_in_the_error(make_edition):
    ed = make_edition([GOOD])
    src = ed.root / "highlights" / "001-first-thing.json"
    (ed.root / "highlights" / "001-first-thing 2.json").write_bytes(src.read_bytes())
    with pytest.raises(ValidationError) as e:
        load_highlights(ed)
    assert any(m.startswith("001-first-thing 2.json") and "sync-conflict copy" in m for m in e.value.errors)
