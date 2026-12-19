"""Jinja environment and the small text helpers the templates use."""
from __future__ import annotations

import re
from urllib.parse import quote

import jinja2

from .model import REPO_ROOT, Chapter, Edition, Highlight

ABBREVIATIONS = {"Inc", "Jr", "Dr", "Mr", "Ms", "St", "No", "vs"}
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

_SENTENCE_END = re.compile(r"\.[”’]?(?=\s+[A-Z“])")


def first_sentence(text: str) -> str:
    """The text up to the end of its first sentence, not fooled by "U.S.", "Inc." or initials."""
    for m in _SENTENCE_END.finditer(text):
        before = text[: m.start()]
        word = re.search(r"(\S*)$", before).group(1).lstrip("(“‘\"")
        if word in ABBREVIATIONS or "." in word:
            continue
        if re.fullmatch(r"[A-Z]", word):
            prev = re.search(r"(\S+)\s+\S+$", before)
            if prev and prev.group(1)[:1].isupper():
                continue  # an initial, as in "Michael J. Kratsios"
        return text[: m.end()]
    return text


def paragraphs(text: str) -> list[str]:
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def number_word(n: int) -> str:
    return NUMBER_WORDS[n] if 0 <= n < len(NUMBER_WORDS) else str(n)


def chapter_groups(edition: Edition, highlights: list[Highlight]) -> list[tuple[Chapter, list[Highlight]]]:
    return [(c, [h for h in highlights if h.chapter == c.name]) for c in edition.chapters]


def make_env() -> jinja2.Environment:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(REPO_ROOT / "templates"),
        autoescape=jinja2.select_autoescape(["html"]),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["first_sentence"] = first_sentence
    env.filters["paragraphs"] = paragraphs
    env.filters["number_word"] = number_word
    env.filters["urlquote"] = lambda s: quote(str(s), safe="")
    return env
