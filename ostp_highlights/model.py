"""Highlight and edition data: loading, validation and writing.

One JSON file per highlight, named ``NNN-<slug>.json``: the number is the report order and the
rest is the page address. The file holds exactly the keys in ``FIELDS``.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent

FIELDS = ("year", "chapter", "subsection", "title", "text", "photo", "top_ten_rank")
COLORS = {"red": "#D52B1E", "yellow": "#F2C200", "blue": "#1F4E9F"}
PATTERNS = ("solid", "hatch", "dot")

_FILE_RE = re.compile(r"^(\d{3})-([a-z0-9][a-z0-9-]*)\.json$")


class ValidationError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class Photo:
    file: str
    caption: str


@dataclass(frozen=True)
class Highlight:
    year: int
    chapter: str
    subsection: str
    title: str
    text: str
    photo: Photo | None
    top_ten_rank: int | None
    order: int
    slug: str

    def to_json(self) -> dict:
        return {
            "year": self.year,
            "chapter": self.chapter,
            "subsection": self.subsection,
            "title": self.title,
            "text": self.text,
            "photo": None if self.photo is None else {"file": self.photo.file, "caption": self.photo.caption},
            "top_ten_rank": self.top_ten_rank,
        }


@dataclass(frozen=True)
class Chapter:
    name: str
    color: str
    pattern: str


@dataclass(frozen=True)
class Edition:
    year: int
    title: str
    report_title: str
    label: str
    published: str
    pdf: str
    pages: int
    summary: str
    chapters: tuple[Chapter, ...]
    photo_matches: dict[int, str]
    url: str
    root: Path


def slugify(title: str) -> str:
    s = title.replace("&", " and ")
    s = re.sub(r"[’'“”\"]", "", s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    if len(s) > 80:
        s = s[:81]
        s = s[: s.rfind("-")] if "-" in s else s[:80]
    return s


EDITION_KEYS = ("year", "title", "report_title", "label", "published", "pdf", "pages", "summary",
                "url", "chapters", "photo_matches")


def load_edition(root: Path) -> Edition:
    """Read edition.json, collecting every problem into one ValidationError."""
    root = Path(root)
    path = root / "edition.json"
    if not path.is_file():
        raise ValidationError([f"{root}: no edition.json (is the year right?)"])
    try:
        data = json.loads(path.read_text("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ValidationError([f"edition.json: invalid JSON ({e})"])
    if not isinstance(data, dict):
        raise ValidationError(["edition.json: must be a JSON object"])
    errs = [f"edition.json: missing key '{k}'" for k in EDITION_KEYS if k not in data]
    if errs:
        raise ValidationError(errs)
    for key in ("year", "pages"):
        if isinstance(data[key], bool) or not isinstance(data[key], int):
            errs.append(f"edition.json: {key} must be a whole number")
    for key in ("title", "report_title", "label", "published", "pdf", "summary"):
        if not isinstance(data[key], str):
            errs.append(f"edition.json: {key} must be text")
    url = data["url"]
    if not (isinstance(url, str) and url.startswith("https://") and url.endswith("/")):
        errs.append("edition.json: url must start with https:// and end with / (the edition's web address)")
    chapters: list[Chapter] = []
    if not isinstance(data["chapters"], list) or not data["chapters"]:
        errs.append("edition.json: chapters must be a non-empty list")
    else:
        names, looks = set(), {}
        for c in data["chapters"]:
            if not isinstance(c, dict) or not all(isinstance(c.get(k), str) for k in ("name", "color", "pattern")):
                errs.append("edition.json: each chapter needs text 'name', 'color' and 'pattern'")
                continue
            if c["name"] in names:
                errs.append(f"edition.json: duplicate chapter '{c['name']}'")
            names.add(c["name"])
            if c["color"] not in COLORS:
                errs.append(f"edition.json: chapter '{c['name']}' has unknown color '{c['color']}' "
                            f"(use {', '.join(COLORS)})")
            if c["pattern"] not in PATTERNS:
                errs.append(f"edition.json: chapter '{c['name']}' has unknown pattern '{c['pattern']}' "
                            f"(use {', '.join(PATTERNS)})")
            look = (c["color"], c["pattern"])
            if look in looks:
                errs.append(f"edition.json: chapters '{looks[look]}' and '{c['name']}' have the same color "
                            "and pattern, so their squares would look alike")
            looks.setdefault(look, c["name"])
            chapters.append(Chapter(c["name"], c["color"], c["pattern"]))
    matches: dict[int, str] = {}
    if not isinstance(data["photo_matches"], dict):
        errs.append("edition.json: photo_matches must be an object of page number to highlight title")
    else:
        for k, v in data["photo_matches"].items():
            if not str(k).isdigit() or not isinstance(v, str):
                errs.append(f"edition.json: photo_matches key '{k}' must be a page number with a title")
            else:
                matches[int(k)] = v
    if errs:
        raise ValidationError(errs)
    return Edition(
        year=data["year"], title=data["title"], report_title=data["report_title"], label=data["label"],
        published=data["published"], pdf=data["pdf"], pages=data["pages"], summary=data["summary"],
        chapters=tuple(chapters), photo_matches=matches, url=data["url"], root=root,
    )


def _check(name: str, data: object, edition: Edition) -> list[str]:
    if not isinstance(data, dict):
        return [f"{name}: not a JSON object"]
    errs = [f"{name}: unknown key '{k}'" for k in data if k not in FIELDS]
    errs += [f"{name}: missing key '{k}'" for k in FIELDS if k not in data]
    if errs:
        return errs
    if data["year"] != edition.year:
        errs.append(f"{name}: year {data['year']!r} does not match edition {edition.year}")
    if not isinstance(data["chapter"], str):
        errs.append(f"{name}: chapter must be text")
    elif data["chapter"] not in {c.name for c in edition.chapters}:
        errs.append(f"{name}: unknown chapter '{data['chapter']}'")
    for key in ("subsection", "title", "text"):
        if not isinstance(data[key], str) or not data[key].strip():
            errs.append(f"{name}: {key} must be non-empty text")
    rank = data["top_ten_rank"]
    if rank is not None and (isinstance(rank, bool) or not isinstance(rank, int) or not 1 <= rank <= 10):
        errs.append(f"{name}: top_ten_rank must be 1-10 or null")
    photo = data["photo"]
    if photo is not None:
        if not isinstance(photo, dict) or set(photo) != {"file", "caption"}:
            errs.append(f"{name}: photo needs 'file' and 'caption'")
        elif not isinstance(photo["file"], str) or not photo["file"]:
            errs.append(f"{name}: photo file must be text, like \"photos/name.jpg\"")
        elif not isinstance(photo["caption"], str):
            errs.append(f"{name}: photo caption must be text (use \"\" for none)")
        elif not (edition.root / photo["file"]).is_file():
            errs.append(f"{name}: photo file not found: {photo['file']}")
        else:
            try:
                with Image.open(edition.root / photo["file"]) as im:
                    im.verify()
            except Exception:
                errs.append(f"{name}: photo is not a readable image: {photo['file']}")
    return errs


def load_highlights(edition: Edition) -> list[Highlight]:
    errors: list[str] = []
    highlights: list[Highlight] = []
    seen_orders: dict[int, str] = {}
    seen_slugs: dict[str, str] = {}
    seen_ranks: dict[int, str] = {}
    for path in sorted((edition.root / "highlights").glob("*.json")):
        name = path.name
        m = _FILE_RE.match(name)
        if not m:
            if re.search(r" \d+\.json$", name):
                errors.append(f"{name}: looks like a sync-conflict copy (iCloud or Dropbox adds ' 2'); "
                              "compare it with the original and delete one")
            else:
                errors.append(f"{name}: file name must be NNN-<slug>.json")
            continue
        order, slug = int(m.group(1)), m.group(2)
        if order in seen_orders:
            errors.append(f"{name}: duplicate order {order:03d} (also {seen_orders[order]})")
        if slug in seen_slugs:
            errors.append(f"{name}: duplicate slug '{slug}' (also {seen_slugs[slug]})")
        seen_orders.setdefault(order, name)
        seen_slugs.setdefault(slug, name)
        try:
            data = json.loads(path.read_text("utf-8"))
        except UnicodeDecodeError:
            errors.append(f"{name}: not saved as UTF-8 text; re-save it as UTF-8")
            continue
        except json.JSONDecodeError as e:
            errors.append(f"{name}: invalid JSON ({e})")
            continue
        errs = _check(name, data, edition)
        errors += errs
        if errs:
            continue
        rank = data["top_ten_rank"]
        if rank is not None:
            if rank in seen_ranks:
                errors.append(f"{name}: duplicate top_ten_rank {rank} (also {seen_ranks[rank]})")
            seen_ranks.setdefault(rank, name)
        photo = None if data["photo"] is None else Photo(data["photo"]["file"], data["photo"]["caption"])
        highlights.append(Highlight(data["year"], data["chapter"], data["subsection"], data["title"],
                                    data["text"], photo, rank, order, slug))
    if errors:
        raise ValidationError(errors)
    return sorted(highlights, key=lambda h: h.order)


def write_highlights(edition: Edition, highlights: list[Highlight]) -> None:
    folder = edition.root / "highlights"
    folder.mkdir(parents=True, exist_ok=True)
    for h in highlights:
        text = json.dumps(h.to_json(), ensure_ascii=False, indent=2) + "\n"
        (folder / f"{h.order:03d}-{h.slug}.json").write_text(text, "utf-8")
