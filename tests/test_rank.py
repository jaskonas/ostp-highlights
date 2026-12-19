import json

import pytest

from ostp_highlights.model import REPO_ROOT, ValidationError, load_edition, load_highlights
from ostp_highlights.rank import Board, apply_ranks, main, read_candidates, starting_order


def _h(title, chapter="Alpha", rank=None):
    return {"year": 2025, "chapter": chapter, "subsection": "S", "title": title, "text": f"{title} text.",
            "photo": None, "top_ten_rank": rank}


@pytest.fixture
def five(make_edition):
    ed = make_edition([_h("Apple", rank=2), _h("Banana"), _h("Cherry", "Beta"), _h("Date"), _h("Elder", rank=1)])
    return ed, load_highlights(ed)


def _ranks(ed):
    return {h.slug: h.top_ten_rank for h in load_highlights(ed)}


def test_apply_ranks_sets_order_clears_the_rest_and_touches_only_changed_files(five):
    ed, hs = five
    before = {p.name: p.read_bytes() for p in (ed.root / "highlights").iterdir()}
    changed = apply_ranks(ed, hs, ["cherry", "apple"])
    assert _ranks(ed) == {"apple": 2, "banana": None, "cherry": 1, "date": None, "elder": None}
    assert sorted(p.name for p in changed) == ["003-cherry.json", "005-elder.json"]
    after = {p.name: p.read_bytes() for p in (ed.root / "highlights").iterdir()}
    assert [n for n in before if before[n] != after[n]] == ["003-cherry.json", "005-elder.json"]
    saved = json.loads(after["003-cherry.json"])
    assert list(saved) == ["year", "chapter", "subsection", "title", "text", "photo", "top_ten_rank"]
    assert after["003-cherry.json"].endswith(b"\n")


@pytest.mark.parametrize("slugs,needle", [
    (["apple"] * 2, "more than once"),
    (["apple", "nope"], "no highlight 'nope'"),
    ([f"s{i}" for i in range(11)], "at most 10"),
])
def test_apply_ranks_refuses_bad_lists_and_writes_nothing(five, slugs, needle):
    ed, hs = five
    before = _ranks(ed)
    with pytest.raises(ValidationError) as e:
        apply_ranks(ed, hs, slugs)
    assert any(needle in m for m in e.value.errors), e.value.errors
    assert _ranks(ed) == before


def test_read_candidates_skips_comments_and_names_unknown_slugs(five):
    ed, hs = five
    (ed.root / "top-ten-candidates.txt").write_text(
        "# my picks\n\ndate   # reason\n004-date.json\nbanana\n", "utf-8")
    assert read_candidates(ed, hs) == ["date", "banana"]
    (ed.root / "top-ten-candidates.txt").write_text("date\nfig\n", "utf-8")
    with pytest.raises(ValidationError) as e:
        read_candidates(ed, hs)
    assert "top-ten-candidates.txt line 2: no highlight 'fig'" in e.value.errors


def test_starting_order_is_ranked_then_candidates_then_nothing_else(five):
    ed, hs = five
    order = starting_order(hs, ["date", "apple", "banana"])
    assert [h.slug for h in order] == ["elder", "apple", "date", "banana"]
    assert [h.slug for h in starting_order(hs, None)] == ["elder", "apple", "banana", "cherry", "date"]


def test_board_carries_a_held_item_and_sends_items_to_a_rank(five):
    ed, hs = five
    assert not Board(starting_order(hs, None)[:2], saved=["elder", "apple"]).dirty
    b = Board(starting_order(hs, None), saved=["elder", "apple"])
    assert b.dirty                                                         # 5 listed, 2 saved
    b.press("down"); b.press("grab"); b.press("down"); b.press("down")     # carry apple to third
    assert [h.slug for h in b.items] == ["elder", "banana", "cherry", "apple", "date"]
    assert b.cursor == 3 and b.held
    b.press("grab"); b.press("up")                                         # put down, then just move
    assert [h.slug for h in b.items][3] == "apple" and b.cursor == 2 and not b.held
    b.press("1")                                                           # cherry to rank 1
    assert [h.slug for h in b.items] == ["cherry", "elder", "banana", "apple", "date"] and b.cursor == 0
    b.press("up"); b.press("grab"); b.press("up")                          # never leaves the list
    assert b.cursor == 0 and b.items[0].slug == "cherry"
    assert b.dirty and [h.slug for h in b.top] == ["cherry", "elder", "banana", "apple", "date"]


def test_board_top_is_the_first_ten(make_edition):
    ed = make_edition([_h(f"Item {i}") for i in range(12)])
    b = Board(starting_order(load_highlights(ed), None), saved=[])
    assert len(b.top) == 10 and b.items[10] not in b.top
    b.press("end"); b.press("0")                                           # last item to rank 10
    assert b.top[-1].slug == "item-11"
    b.add(b.items[0])                                                      # already listed: ignored
    assert len(b.items) == 12


def test_cli_set_accepts_slugs_or_numbers_then_show_and_clear(five, capsys):
    ed, _ = five
    d = str(ed.root.parent)
    assert main(["2025", "--editions-dir", d, "--set", "3", "banana", "001"]) == 0
    assert _ranks(ed) == {"apple": 3, "banana": 2, "cherry": 1, "date": None, "elder": None}
    capsys.readouterr()
    assert main(["2025", "--editions-dir", d, "--show"]) == 0
    assert capsys.readouterr().out.splitlines()[:3] == [" 1  Cherry  (Beta)", " 2  Banana  (Alpha)",
                                                        " 3  Apple  (Alpha)"]
    assert main(["2025", "--editions-dir", d, "--clear"]) == 0
    assert set(_ranks(ed).values()) == {None}
    assert main(["2025", "--editions-dir", d, "--set", "zzz"]) == 1
    assert "no highlight 'zzz'" in capsys.readouterr().err


def test_interactive_mode_needs_a_terminal(five, capsys, monkeypatch):
    ed, _ = five
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    assert main(["2025", "--editions-dir", str(ed.root.parent)]) == 1
    assert "--set" in capsys.readouterr().err


def test_committed_2025_candidates_are_real_highlights():
    ed = load_edition(REPO_ROOT / "editions/2025")
    hs = load_highlights(ed)
    picks = read_candidates(ed, hs)
    assert len(picks) == len(set(picks)) >= 10
