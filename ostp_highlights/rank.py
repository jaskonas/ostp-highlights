"""Choose the Top Ten from the terminal.

    python -m ostp_highlights.rank 2025                  # full-screen ranker
    python -m ostp_highlights.rank 2025 --show           # print the current Top Ten
    python -m ostp_highlights.rank 2025 --set 1 6 68     # rank these, in order (numbers, slugs or file names)
    python -m ostp_highlights.rank 2025 --clear          # remove every rank

The ranker lists the highlights already ranked, then the ones in editions/<year>/top-ten-candidates.txt
(or, without that file, every highlight). The first ten in the list are the Top Ten. Saving writes
top_ten_rank into each highlight file whose rank changed, and clears every other rank.
"""
from __future__ import annotations

import argparse
import re
import sys
import textwrap
from dataclasses import replace
from pathlib import Path

from .model import REPO_ROOT, Edition, Highlight, ValidationError, load_edition, load_highlights, write_highlight

TOP = 10
CANDIDATES = "top-ten-candidates.txt"


# --- Data ------------------------------------------------------------------------------------------

def _lookup(token: str, highlights: list[Highlight]) -> Highlight | None:
    """A highlight named by its number (68 or 068), slug, or file name (068-slug.json)."""
    token = token.strip()
    if token.endswith(".json"):
        token = token[:-5]
    m = re.fullmatch(r"\d{3}-(.+)", token)
    if m:
        token = m.group(1)
    for h in highlights:
        if (token.isdigit() and h.order == int(token)) or h.slug == token:
            return h
    return None


def resolve(tokens: list[str], highlights: list[Highlight]) -> list[str]:
    errors, slugs = [], []
    for t in tokens:
        h = _lookup(t, highlights)
        if h is None:
            errors.append(f"no highlight '{t}'")
        else:
            slugs.append(h.slug)
    if errors:
        raise ValidationError(errors)
    return slugs


def read_candidates(edition: Edition, highlights: list[Highlight]) -> list[str] | None:
    """Slugs listed in the edition's candidates file, in order; None if there is no file."""
    path = edition.root / CANDIDATES
    if not path.is_file():
        return None
    slugs, errors = [], []
    for n, line in enumerate(path.read_text("utf-8").splitlines(), 1):
        token = line.split("#", 1)[0].strip()
        if not token:
            continue
        h = _lookup(token.split()[0], highlights)
        if h is None:
            errors.append(f"{CANDIDATES} line {n}: no highlight '{token.split()[0]}'")
        elif h.slug not in slugs:
            slugs.append(h.slug)
    if errors:
        raise ValidationError(errors)
    return slugs


def starting_order(highlights: list[Highlight], candidates: list[str] | None) -> list[Highlight]:
    """Ranked highlights in rank order, then the candidates (or, with none, every other highlight)."""
    ranked = sorted((h for h in highlights if h.top_ten_rank), key=lambda h: h.top_ten_rank)
    by_slug = {h.slug: h for h in highlights}
    rest = highlights if candidates is None else [by_slug[s] for s in candidates]
    seen = {h.slug for h in ranked}
    return ranked + [h for h in rest if h.slug not in seen and not seen.add(h.slug)]


def apply_ranks(edition: Edition, highlights: list[Highlight], slugs: list[str]) -> list[Path]:
    """Rank `slugs` 1, 2, 3... and clear every other rank. Writes only files whose rank changes."""
    errors = []
    if len(slugs) > TOP:
        errors.append(f"at most {TOP} highlights can be ranked; got {len(slugs)}")
    known = {h.slug for h in highlights}
    for s in dict.fromkeys(slugs):
        if slugs.count(s) > 1:
            errors.append(f"'{s}' is listed more than once")
        if s not in known:
            errors.append(f"no highlight '{s}'")
    if errors:
        raise ValidationError(errors)
    rank = {s: i for i, s in enumerate(slugs, 1)}
    return [write_highlight(edition, replace(h, top_ten_rank=rank.get(h.slug)))
            for h in highlights if h.top_ten_rank != rank.get(h.slug)]


# --- The board: list state and key handling, kept apart from the screen so it can be tested -------

class Board:
    def __init__(self, items: list[Highlight], saved: list[str]):
        self.items = list(items)
        self.saved = list(saved)
        self.cursor = 0
        self.held = False

    @property
    def top(self) -> list[Highlight]:
        return self.items[:TOP]

    @property
    def dirty(self) -> bool:
        return [h.slug for h in self.top] != self.saved

    def _move_to(self, i: int) -> None:
        i = max(0, min(i, len(self.items) - 1))
        self.items.insert(i, self.items.pop(self.cursor))
        self.cursor = i

    def press(self, key: str) -> None:
        if not self.items:
            return
        last = len(self.items) - 1
        if key in ("up", "down", "home", "end"):
            target = {"up": self.cursor - 1, "down": self.cursor + 1, "home": 0, "end": last}[key]
            target = max(0, min(target, last))
            if self.held:
                self._move_to(target)
            else:
                self.cursor = target
        elif key == "grab":
            self.held = not self.held
        elif key in "1234567890" and len(key) == 1:
            self._move_to(int(key) - 1 if key != "0" else 9)
            self.held = False

    def add(self, h: Highlight) -> None:
        if all(i.slug != h.slug for i in self.items):
            self.items.append(h)
            self.cursor = len(self.items) - 1
            self.held = False

    def mark_saved(self) -> None:
        self.saved = [h.slug for h in self.top]


# --- The screen ------------------------------------------------------------------------------------

HELP = ("↑↓ move   space pick up / put down   1-9, 0 send to rank 1-10   enter read   / add   "
        "s save   q quit")
KEYS = {"KEY_UP": "up", "k": "up", "KEY_DOWN": "down", "j": "down", "KEY_HOME": "home", "g": "home",
        "KEY_END": "end", "G": "end", " ": "grab"}


def _key_name(curses, k) -> str:
    if isinstance(k, int):
        return curses.keyname(k).decode("ascii", "replace")
    return {"\n": "enter", "\r": "enter", "\x1b": "esc"}.get(k, k)


class Screen:
    def __init__(self, curses, stdscr, board: Board, edition: Edition, highlights: list[Highlight]):
        self.c, self.s, self.b, self.ed, self.all = curses, stdscr, board, edition, highlights
        self.msg = ""
        self.changed: list[Path] = []
        self.colors = {}
        if curses.has_colors():
            curses.use_default_colors()
            for n, (name, col) in enumerate((("red", curses.COLOR_RED), ("yellow", curses.COLOR_YELLOW),
                                             ("blue", curses.COLOR_BLUE)), 1):
                curses.init_pair(n, col, -1)
                self.colors[name] = curses.color_pair(n)
        self.chapter_color = {c.name: c.color for c in edition.chapters}

    def put(self, y: int, x: int, text: str, attr: int = 0) -> None:
        rows, cols = self.s.getmaxyx()
        if 0 <= y < rows and x < cols - 1:
            try:
                self.s.addnstr(y, x, text, cols - 1 - x, attr)
            except self.c.error:
                pass

    def draw(self) -> None:
        c, s, b = self.c, self.s, self.b
        s.erase()
        rows, cols = s.getmaxyx()
        state = "unsaved changes" if b.dirty else "saved"
        self.put(0, 0, f" Top Ten · {self.ed.year}", c.A_BOLD)
        self.put(0, max(0, cols - len(state) - 2), state, c.A_DIM if not b.dirty else c.A_BOLD)
        lines = []                                   # (item index or None for the divider)
        for i in range(len(b.items)):
            lines.append(i)
            if i == TOP - 1 and len(b.items) > TOP:
                lines.append(None)
        top, height = 2, max(1, rows - 5)
        at = lines.index(b.cursor)
        offset = min(max(0, at - height // 2), max(0, len(lines) - height))
        for row, entry in enumerate(lines[offset:offset + height]):
            y = top + row
            if entry is None:
                self.put(y, 1, "─" * 4 + " above this line: the Top Ten " + "─" * max(0, cols - 40), c.A_DIM)
                continue
            h = b.items[entry]
            here = entry == b.cursor
            attr = (c.A_REVERSE | c.A_BOLD) if here and b.held else c.A_REVERSE if here else 0
            num = f"{entry + 1:>3}" if entry < TOP else "   "
            self.put(y, 0, (" ↕" if here and b.held else "  ") + num + " ", attr)
            self.put(y, 6, "██", self.colors.get(self.chapter_color.get(h.chapter, ""), 0))
            label = f" {h.chapter[:16]:<16} "
            self.put(y, 8, label, c.A_DIM | (attr & c.A_REVERSE))
            title = h.title + ("  [photo]" if h.photo else "")
            self.put(y, 8 + len(label), title.ljust(max(0, cols - 9 - len(label))), attr)
        self.put(rows - 3, 1, self.msg, c.A_BOLD)
        for i, part in enumerate(textwrap.wrap(HELP, max(20, cols - 2))[:2]):
            self.put(rows - 2 + i, 1, part, c.A_DIM)
        s.refresh()

    def ask(self, question: str) -> bool:
        self.msg = question + " (y/n)"
        self.draw()
        while True:
            k = self.s.get_wch()
            if k in ("y", "Y"):
                return True
            if k in ("n", "N", "\x1b", "q"):
                return False

    def read(self, h: Highlight) -> None:
        start = 0
        while True:
            self.s.erase()
            rows, cols = self.s.getmaxyx()
            width = max(20, min(cols - 4, 90))
            body = textwrap.wrap(h.title, width) + [""] + [f"{h.chapter} / {h.subsection}"] + [""]
            body += textwrap.wrap(h.text, width)
            if h.photo:
                body += ["", f"Photo: {h.photo.caption or h.photo.file}"]
            for i, line in enumerate(body[start:start + rows - 2]):
                self.put(i + 1, 2, line, self.c.A_BOLD if start + i < len(textwrap.wrap(h.title, width)) else 0)
            self.put(rows - 1, 2, "↑↓ scroll   any other key: back to the list", self.c.A_DIM)
            self.s.refresh()
            k = _key_name(self.c, self.s.get_wch())
            if KEYS.get(k) == "up":
                start = max(0, start - 1)
            elif KEYS.get(k) == "down":
                start = min(max(0, len(body) - (rows - 2)), start + 1)
            elif k != "KEY_RESIZE":
                return

    def find(self) -> None:
        query = ""
        while True:
            self.msg = f"Add a highlight. Type part of its title, then Enter (Esc cancels): {query}"
            self.draw()
            k = self.s.get_wch()
            name = _key_name(self.c, k)
            if name == "esc":
                self.msg = ""
                return
            if name == "enter":
                break
            if name in ("KEY_BACKSPACE", "^?", "^H") or k in ("\x7f", "\b"):
                query = query[:-1]
            elif isinstance(k, str) and k.isprintable():
                query += k
        listed = {h.slug for h in self.b.items}
        hits = [h for h in self.all if query.lower() in h.title.lower() and h.slug not in listed]
        if not hits:
            self.msg = f"No other highlight has “{query}” in its title."
            return
        rows, cols = self.s.getmaxyx()
        self.s.erase()
        self.put(0, 1, f"Highlights matching “{query}”. Press a number to add one to the list, any other key to cancel.",
                 self.c.A_BOLD)
        for i, h in enumerate(hits[:9], 1):
            self.put(i + 1, 2, f"{i}  {h.title}  ({h.chapter})")
        if len(hits) > 9:
            self.put(12, 2, f"…and {len(hits) - 9} more. Type more of the title to narrow it.", self.c.A_DIM)
        self.s.refresh()
        k = self.s.get_wch()
        if isinstance(k, str) and k in "123456789" and len(k) == 1 and int(k) <= min(9, len(hits)):
            self.b.add(hits[int(k) - 1])
            self.msg = f"Added “{hits[int(k) - 1].title}” at the bottom. Use space and ↑ to move it up."
        else:
            self.msg = ""

    def save(self) -> None:
        if not self.ask(f"Save these {len(self.b.top)} as the Top Ten?"):
            self.msg = "Not saved."
            return
        hs = load_highlights(self.ed)                 # re-read, so edits made elsewhere aren't lost
        changed = apply_ranks(self.ed, hs, [h.slug for h in self.b.top])
        self.changed += changed
        self.b.mark_saved()
        self.msg = f"Saved. {len(changed)} highlight file(s) changed."

    def run(self) -> None:
        try:
            self.c.curs_set(0)
        except self.c.error:
            pass
        while True:
            self.draw()
            name = _key_name(self.c, self.s.get_wch())
            self.msg = "" if name != "KEY_RESIZE" else self.msg
            if name in ("q", "esc"):
                if not self.b.dirty or self.ask("Quit without saving the Top Ten shown?"):
                    return
                self.msg = ""
            elif name == "s":
                self.save()
            elif name == "enter" and self.b.items:
                self.read(self.b.items[self.b.cursor])
            elif name == "/":
                self.find()
            elif name in KEYS:
                self.b.press(KEYS[name])
            elif name in tuple("1234567890"):
                self.b.press(name)


def _interactive(edition: Edition, highlights: list[Highlight]) -> list[Path]:
    import curses
    import locale

    locale.setlocale(locale.LC_ALL, "")
    board = Board(starting_order(highlights, read_candidates(edition, highlights)),
                  saved=[h.slug for h in sorted((h for h in highlights if h.top_ten_rank),
                                                key=lambda h: h.top_ten_rank)])
    changed: list[Path] = []

    def go(stdscr):
        try:
            curses.set_escdelay(25)
        except AttributeError:
            pass
        screen = Screen(curses, stdscr, board, edition, highlights)
        screen.run()
        changed.extend(screen.changed)

    curses.wrapper(go)
    return changed


# --- Command line ----------------------------------------------------------------------------------

def _show(highlights: list[Highlight]) -> None:
    ranked = sorted((h for h in highlights if h.top_ten_rank), key=lambda h: h.top_ten_rank)
    if not ranked:
        print("No highlights are ranked yet.")
    for h in ranked:
        print(f"{h.top_ten_rank:2d}  {h.title}  ({h.chapter})")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m ostp_highlights.rank",
                                description="Choose the Top Ten. With no option, opens the full-screen ranker.")
    p.add_argument("year", type=int)
    p.add_argument("--editions-dir", type=Path, default=REPO_ROOT / "editions")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--show", action="store_true", help="print the current Top Ten")
    g.add_argument("--set", nargs="+", metavar="HIGHLIGHT",
                   help="rank these highlights in this order: numbers (68), slugs or file names")
    g.add_argument("--clear", action="store_true", help="remove every rank")
    args = p.parse_args(argv)
    try:
        edition = load_edition(args.editions_dir / str(args.year))
        highlights = load_highlights(edition)
        if args.set is not None or args.clear:
            changed = apply_ranks(edition, highlights, [] if args.clear else resolve(args.set, highlights))
            print(f"{len(changed)} highlight file(s) changed.")
            _show(load_highlights(edition))
            return 0
        if args.show:
            _show(highlights)
            return 0
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            print("The ranker needs a terminal. To rank without one, use --set.", file=sys.stderr)
            return 1
        changed = _interactive(edition, highlights)
    except ValidationError as e:
        print("\n".join(e.errors), file=sys.stderr)
        return 1
    if changed:
        print(f"Saved the Top Ten ({len(changed)} highlight file(s) changed):")
        _show(load_highlights(edition))
        print("\nPreview:  .venv/bin/python -m ostp_highlights.build 2025\n"
              "Publish:  commit the changed files in editions/ and push to main.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
