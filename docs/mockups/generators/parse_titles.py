"""First-pass parse of the 2025 report: chapter, subsection, title, page for each highlight (mockup aid)."""
import json
import re
import sys

src, out = sys.argv[1], sys.argv[2]
lines = open(src, encoding="utf-8").read().split("\n")

CHAPTERS = {
    "Artificial Intelligence": ["AI Innovation", "AI R&D and AI for Science", "Federal AI Adoption", "AI Infrastructure",
                                "Semiconductors & AI Chips", "International AI Engagement", "AI Workforce",
                                "AI & Children’s Wellbeing"],
    "Quantum Technology": ["Quantum R&D", "Quantum Computing", "Advanced Quantum Applications", "Quantum Commercialization"],
    "Nuclear Technologies": ["Nuclear Energy", "Nuclear Power Applications", "Nuclear Fusion"],
    "Biotechnology & Health": ["Biological Discovery", "AI & Digital Health", "Health & Pharmaceutical Innovations"],
    "Advanced Transportation": ["Unmanned Aircraft Systems", "Advanced Air Mobility", "Supersonic Flight",
                                "Autonomous Vehicles", "Transportation Safety", "Surface Transportation"],
    "Space": ["Space Exploration", "Commercial Space", "Space Security", "Space Science"],
    "Spectrum and 6G": ["6G Innovation", "Broadband", "Space Applications"],
    "Advanced Manufacturing and Materials": ["Advanced Manufacturing", "Advanced Materials", "Critical Minerals"],
}
small = {"a", "an", "the", "and", "or", "of", "for", "to", "in", "on", "at", "by", "with", "from", "into", "as",
         "via", "its", "s", "vs"}
title_re = re.compile(r"^([A-Z0-9][^.]{6,140}?)\.\s+(\S.*)$")
skip_starts = ("On ", "In ", "The ", "This ", "President", "Since", "Through", "Pursuant", "Under", "As ", "At ")

page = 1
chapter = subsection = None
entries = []
for i, raw in enumerate(lines):
    if "\f" in raw:
        page += raw.count("\f")
    s = raw.replace("\f", "").strip()
    if i > 120 and s in CHAPTERS:
        chapter, subsection = s, None
        continue
    if chapter and s in CHAPTERS[chapter]:
        subsection = s
        continue
    if not chapter:
        continue
    m = title_re.match(s)
    if not m:
        continue
    t = m.group(1)
    words = re.findall(r"[A-Za-z][\w’'\-]*", t)
    if not (2 <= len(words) <= 16):
        continue
    caps = [w for w in words if w.lower() not in small]
    if not caps or sum(w[0].isupper() for w in caps) / len(caps) < 0.85 or t.startswith(skip_starts):
        continue
    entries.append({"chapter": chapter, "subsection": subsection, "title": t, "page": page})

json.dump(entries, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(len(entries), Counter(e["chapter"] for e in entries))
print(sum(1 for e in entries if not e["subsection"]), "without subsection")
for e in entries[:3]:
    print(e)
