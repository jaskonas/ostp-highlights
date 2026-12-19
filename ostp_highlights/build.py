"""Build one edition's static site: ``python -m ostp_highlights.build 2025`` writes ``site/2025/``.

Everything is validated before anything is written, and the new site is assembled in a temporary
folder that replaces the old one only when it is complete, so a failed build leaves the last good
site in place. All links are relative, so the folder works from any path or host.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

from .images import make_images
from .model import REPO_ROOT, Edition, Highlight, ValidationError, load_edition, load_highlights
from .render import chapter_groups, make_env


MARKER = ".ostp-highlights-build"   # written into every build; only folders holding it are replaced


def check_out_dir(out: Path, editions_dir: Path) -> None:
    """Refuse output folders whose replacement would destroy something the build didn't make."""
    target = Path(out).expanduser().resolve()
    protected = [REPO_ROOT, Path(editions_dir).resolve(), Path.home().resolve()]
    if target == Path(target.anchor) or any(target == p or target in p.parents for p in protected):
        raise ValidationError([f"output folder {out}: refusing to replace it, because it is or contains "
                               "the project, the editions or your home folder; choose an empty folder"])
    if target.is_file():
        raise ValidationError([f"output folder {out}: is a file"])
    if target.is_dir() and any(target.iterdir()):
        ours = (target / MARKER).is_file() or ((target / "index.html").is_file() and (target / "static").is_dir())
        if not ours:
            raise ValidationError([f"output folder {out}: not empty and not a site this build made; "
                                   "choose an empty or new folder"])


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


def _render_site(edition: Edition, highlights: list[Highlight], out: Path) -> None:
    env = make_env()
    groups = chapter_groups(edition, highlights)
    common = {"edition": edition, "groups": groups, "highlights": highlights}

    _write(out / "index.html", env.get_template("main.html").render(**common, root="", page="home"))
    for i, h in enumerate(highlights):
        prev_h = highlights[i - 1] if i > 0 else None
        next_h = highlights[i + 1] if i + 1 < len(highlights) else None
        _write(out / "highlights" / h.slug / "index.html",
               env.get_template("highlight.html").render(
                   **common, root="../../", page="highlight", h=h, prev_h=prev_h, next_h=next_h,
                   page_url=f"{edition.url}highlights/{h.slug}/",
                   chapter=next(c for c, _ in groups if c.name == h.chapter)))
    ranked = sorted((h for h in highlights if h.top_ten_rank), key=lambda h: h.top_ten_rank)
    _write(out / "top-ten" / "index.html",
           env.get_template("top_ten.html").render(**common, root="../", page="top-ten", ranked=ranked))
    about_path = edition.root / "about.html"
    about = about_path.read_text("utf-8") if about_path.is_file() else ""
    _write(out / "about" / "index.html",
           env.get_template("about.html").render(**common, root="../", page="about", about=about))

    shutil.copytree(REPO_ROOT / "static", out / "static")
    make_images(edition, highlights, out)
    shutil.copy2(edition.root / edition.pdf, out / edition.pdf)


def build(year: int, out_dir: Path | None = None, editions_dir: Path = REPO_ROOT / "editions") -> Path:
    edition = load_edition(Path(editions_dir) / str(year))
    errors: list[str] = []
    try:
        highlights = load_highlights(edition)      # validate everything before anything is written
    except ValidationError as e:
        errors += e.errors
    if not (edition.root / edition.pdf).is_file():
        errors.append(f"edition.json: report file not found: {edition.pdf}")
    if errors:
        raise ValidationError(errors)
    ranks = sum(1 for h in highlights if h.top_ten_rank)
    if ranks < 10:
        print(f"Top Ten: {ranks} of 10 ranks set", file=sys.stderr)
    out = Path(out_dir) if out_dir is not None else REPO_ROOT / "site" / str(year)
    check_out_dir(out, editions_dir)
    out = out.expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".{out.name}-", dir=out.parent))
    try:
        os.chmod(tmp, 0o755)   # mkdtemp makes it private; web servers need to read it
        _render_site(edition, highlights, tmp)
        (tmp / MARKER).write_text("Built by python -m ostp_highlights.build; safe to replace.\n", "utf-8")
        if out.exists():
            shutil.rmtree(out)
        tmp.rename(out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ostp_highlights.build",
                                 description="Build one edition's static site into site/<year>/.")
    ap.add_argument("year", type=int)
    ap.add_argument("--out", type=Path, default=None, help="output folder (default: site/<year>)")
    args = ap.parse_args(argv)
    try:
        out = build(args.year, out_dir=args.out)
    except ValidationError as e:
        print(f"build failed: {len(e.errors)} problem(s):", file=sys.stderr)
        for err in e.errors:
            print(f"  {err}", file=sys.stderr)
        return 1
    print(f"built {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
