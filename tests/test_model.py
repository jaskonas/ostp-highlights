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
    assert ed.photo_matches and all(isinstance(k, int) and v for k, v in ed.photo_matches.items())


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


@pytest.mark.parametrize("bad,needle", [
    ({**GOOD, "chapter": ["Alpha"]}, "chapter must be text"),
    ({**GOOD, "title": 5}, "title must be non-empty text"),
    ({**GOOD, "photo": {"file": 5, "caption": ""}}, "photo file must be text"),
    ({**GOOD, "photo": {"file": "photos/x.jpg", "caption": None}}, "photo caption must be text"),
    ({**GOOD, "top_ten_rank": "1"}, "top_ten_rank must be 1-10"),
])
def test_wrong_types_are_named_errors_not_crashes(make_edition, bad, needle):
    ed = make_edition([GOOD, bad])
    with pytest.raises(ValidationError) as e:
        load_highlights(ed)
    assert any(m.startswith("002-") and needle in m for m in e.value.errors), e.value.errors


def test_file_that_is_not_utf8_is_named(make_edition):
    ed = make_edition([GOOD])
    (ed.root / "highlights" / "002-latin.json").write_bytes(
        '{"title": "Caf\u00e9"}'.encode("latin-1"))
    with pytest.raises(ValidationError) as e:
        load_highlights(ed)
    assert any(m.startswith("002-latin.json") and "UTF-8" in m for m in e.value.errors)


def test_photo_that_is_not_an_image_is_named(make_edition):
    ed = make_edition([GOOD])
    (ed.root / "photos").mkdir()
    (ed.root / "photos" / "fake.jpg").write_bytes(b"not a jpeg")
    import json as _json
    f = ed.root / "highlights" / "001-first-thing.json"
    f.write_text(_json.dumps({**GOOD, "photo": {"file": "photos/fake.jpg", "caption": ""}}), "utf-8")
    with pytest.raises(ValidationError) as e:
        load_highlights(ed)
    assert any(m.startswith("001-first-thing.json") and "not a readable image" in m for m in e.value.errors)


def _edition_with(tmp_path, data, raw=None):
    import json as _json
    root = tmp_path / "ed" / "2025"
    root.mkdir(parents=True)
    (root / "edition.json").write_text(raw if raw is not None else _json.dumps(data), "utf-8")
    return root


@pytest.mark.parametrize("change,needle", [
    (lambda d: d.pop("summary"), "missing key 'summary'"),
    (lambda d: d["photo_matches"].update({"eight": "X"}), "photo_matches key 'eight'"),
    (lambda d: d["chapters"].append(dict(d["chapters"][0])), "duplicate chapter 'Alpha'"),
    (lambda d: d["chapters"].append({"name": "Gamma", "color": "blue", "pattern": "solid"}),
     "same color and pattern"),
    (lambda d: d["chapters"][0].update({"color": "green"}), "unknown color 'green'"),
    (lambda d: d.pop("url"), "missing key 'url'"),
    (lambda d: d.update({"url": "http://example.org/x/"}), "url must start with https:// and end with /"),
    (lambda d: d.update({"url": "https://example.org/x"}), "url must start with https:// and end with /"),
])
def test_edition_json_problems_are_named(tmp_path, change, needle):
    import copy
    from conftest import MIN_EDITION
    data = copy.deepcopy(MIN_EDITION); change(data)
    with pytest.raises(ValidationError) as e:
        load_edition(_edition_with(tmp_path, data))
    assert any(m.startswith("edition.json") and needle in m for m in e.value.errors), e.value.errors


def test_edition_json_that_is_not_json_or_missing_is_named(tmp_path):
    with pytest.raises(ValidationError) as e:
        load_edition(_edition_with(tmp_path, None, raw="{oops"))
    assert e.value.errors[0].startswith("edition.json: invalid JSON")
    with pytest.raises(ValidationError) as e:
        load_edition(tmp_path / "nowhere" / "2026")
    assert "no edition.json" in e.value.errors[0]
