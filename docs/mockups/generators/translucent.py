"""Mockup: translucent color+pattern layer on every square (0.8 vs 0.7), photos included."""
import html
import json
import sys

titles_path, out = sys.argv[1], sys.argv[2]
entries = [e for e in json.load(open(titles_path, encoding="utf-8")) if e["subsection"]]

CH = {
    "Artificial Intelligence": ("blue", "solid"),
    "Quantum Technology": ("blue", "hatch"),
    "Nuclear Technologies": ("yellow", "solid"),
    "Biotechnology & Health": ("red", "solid"),
    "Advanced Transportation": ("red", "hatch"),
    "Space": ("blue", "dot"),
    "Spectrum and 6G": ("yellow", "hatch"),
    "Advanced Manufacturing and Materials": ("red", "dot"),
}
ORDER = list(CH)

# Matched by caption (t2 uncaptioned: best guess; t5 caption covers several nuclear EOs: best guess)
PHOTOS = {
    "Unveiling America’s AI Action Plan": "t1",
    "Building AI Supercomputers": "t2",
    "Incentivizing AI Infrastructure Buildout": "t3",
    "Launching Fostering the Future Together": "t4",
    "Enabling a Nuclear Renaissance": "t5",
    "Unlocking Cures for Pediatric Cancer": "t6",
    "Setting a Bold, Decade-Long Course for American Leadership in Advanced Air Mobility": "t7",
    "Enabling a Meaningful and Sustained Presence on the Moon": "t8",
    "Advancing Manufacturing Innovation": "t9",
}
missing = [k for k in PHOTOS if k not in {e["title"] for e in entries}]
assert not missing, missing

TOP_KEYS = ["AI Action Plan", "Genesis Mission", "Export", "Reactor", "Supersonic", "Drone", "Moon", "6G",
            "Mineral", "Quantum"]
rank = {}
for n, key in enumerate(TOP_KEYS, 1):
    for e in entries:
        if key.lower() in e["title"].lower() and e["title"] not in rank:
            rank[e["title"]] = n
            break

PER_ROW = 4


def sq(e, tip=True):
    color, pattern = CH[e["chapter"]]
    photo = PHOTOS.get(e["title"])
    r = rank.get(e["title"])
    cls = f"sq c-{color} {pattern}" + (" ph" if photo else "")
    style = f' style="background-image:url(/files/{photo}.jpg)"' if photo else ""
    num = f'<span class="rk">{r}</span>' if r else ""
    t = ""
    if tip:
        tipimg = f'<img src="/files/{photo}.jpg" alt="">' if photo else ""
        toptag = f'<span class="tiptop">Top Ten · No. {r}</span>' if r else ""
        t = (f'<span class="tip">{tipimg}<span class="tipk">{html.escape(e["subsection"])}</span>{toptag}'
             f'<span class="tipt">{html.escape(e["title"])}</span></span>')
    return f'<a class="{cls}"{style} href="#" onclick="return false">{num}{t}</a>'


def histogram():
    cols = []
    for ch in ORDER:
        items = [e for e in entries if e["chapter"] == ch]
        rows = [items[i:i + PER_ROW] for i in range(0, len(items), PER_ROW)]
        rows_html = "".join('<div class="row">' + "".join(sq(e) for e in r) + "</div>" for r in reversed(rows))
        cols.append(f'<div class="col"><div class="count">{len(items)}</div><div class="stack">{rows_html}</div></div>')
    labels = "".join(f'<div class="clabel">{html.escape(ch)}</div>' for ch in ORDER)
    return (f'<div class="histo">{"".join(cols)}</div><div class="base"></div>'
            f'<div class="clabels">{labels}</div>')


def closeups():
    photo_entries = [e for e in entries if e["title"] in PHOTOS]
    plain = []
    for pat in ("solid", "hatch", "dot"):
        for e in entries:
            if CH[e["chapter"]][1] == pat and e["title"] not in PHOTOS and e["title"] not in rank:
                plain.append(e)
                break
    cells = "".join(f'<figure>{sq(e, tip=False)}<figcaption>{html.escape(e["title"])}</figcaption></figure>'
                    for e in photo_entries + plain)
    return f'<div class="zoomlabel">Close-up, 3×: the nine photo squares, then a plain solid, hatched and dotted square</div><div class="zoom">{cells}</div>'


CSS = """<style>
@font-face{font-family:"Cinzel";src:url(/files/cinzel-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-600-normal.woff2) format("woff2");font-weight:600}
.mk-note{font-size:14px;margin:0 0 16px;max-width:860px;line-height:1.5}
.alist{display:flex;flex-direction:column;gap:22px}
.aopt.option{display:block;border-radius:0;border:1px solid #E6DDC6;background:#FAF6EC;color:#0E1A2B;padding:22px 44px 26px;min-width:1120px;box-sizing:border-box}
.aopt.option.selected{background:#FAF6EC;border-color:#E6DDC6;outline:3px solid #0E1A2B;outline-offset:3px}
.ahead{display:flex;align-items:baseline;gap:14px;margin-bottom:16px}
.aletter{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:24px}
.aopt h3{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:18px;letter-spacing:.04em;text-transform:uppercase;margin:0}
.aopt .adesc{font-family:"Source Serif 4",Georgia,serif;font-size:14px;color:#4B5568;margin:0}
.histo{display:flex;align-items:flex-end;gap:16px;position:relative}
.col{display:flex;flex-direction:column;width:124px}
.count{font-family:"Public Sans",system-ui,sans-serif;font-variant-numeric:tabular-nums;font-size:12px;color:#4B5568;margin-bottom:5px}
.stack{display:flex;flex-direction:column;gap:3px}
.row{display:flex;gap:3px}
.sq{width:28px;height:28px;box-sizing:border-box;border:1px solid #0E1A2B;position:relative;display:block;flex:none;
    background-color:#FAF6EC;background-size:cover;background-position:center;text-decoration:none}
.sq::before{content:"";position:absolute;inset:0;opacity:var(--a)}
.c-red{--c:#D52B1E}.c-yellow{--c:#F2C200}.c-blue{--c:#1F4E9F}
.sq.solid::before{background:var(--c)}
.sq.hatch::before{background:repeating-linear-gradient(45deg,var(--c) 0 2.6px,transparent 2.6px 6px)}
.sq.dot::before{background:radial-gradient(circle,var(--c) 2.1px,transparent 2.5px) 0 0/6.5px 6.5px}
.a80{--a:.8}.a70{--a:.7}
.sq .rk{position:absolute;inset:0;z-index:2;display:flex;align-items:center;justify-content:center;font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:14px;color:#0E1A2B;background:#FAF6EC;margin:4px;border:1px solid #0E1A2B}
.sq:hover{outline:2px solid #0E1A2B;outline-offset:2px;z-index:5}
.tip{display:none;position:absolute;left:34px;bottom:0;width:250px;background:#FAF6EC;border:1px solid #0E1A2B;padding:10px 12px;z-index:10;color:#0E1A2B}
.sq:hover .tip{display:block}
.col:nth-last-child(-n+3) .tip{left:auto;right:34px}
.tip img{display:block;width:100%;margin-bottom:8px}
.tipk,.tiptop{display:block;font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#4B5568}
.tiptop{color:#8C6A1E;margin-top:2px}
.tipt{display:block;font-family:"Source Serif 4",Georgia,serif;font-size:15px;line-height:1.3;margin-top:4px}
.base{height:1px;background:#0E1A2B;margin-top:8px}
.clabels{display:flex;gap:16px;padding-top:8px}
.clabel{font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#4B5568;line-height:1.3;width:124px}
.zoomlabel{font-family:"Public Sans",system-ui,sans-serif;font-size:11px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#4B5568;margin:28px 0 10px}
.zoom{display:flex;flex-wrap:wrap;gap:14px}
.zoom figure{margin:0;width:90px}
.zoom .sq{zoom:3}
.zoom figcaption{font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;line-height:1.3;color:#4B5568;margin-top:6px}
</style>"""

cards = []
for key, cls, letter, label, desc in [
        ("a80", "a80", "A", "0.8 strength", "Color wins: chapters read at a glance; photos show as a tinted ghost under solid squares and between stripes and dots."),
        ("a70", "a70", "B", "0.7 strength", "Photos come through a little more; solid squares turn a lighter primary over the vellum.")]:
    cards.append(f'<div class="aopt option {cls}" data-choice="{key}" onclick="toggleSelect(this)">'
                 f'<div class="ahead"><span class="aletter">{letter}</span><h3>{label}</h3><p class="adesc">{desc}</p></div>'
                 f'{histogram()}{closeups()}</div>')

page = (CSS + '<h2>Translucent color and pattern on every square</h2>'
        '<p class="mk-note subtitle">Each square\'s chapter color and pattern now sit as a see-through layer: over the vellum on '
        'plain squares, over the picture on photo squares. Photos are now matched to highlights by their captions. '
        'Hover any square for its title; the close-ups show the effect at 3×. Top Ten numbers are still placeholders.</p>'
        f'<div class="options alist">{"".join(cards)}</div>')
with open(out, "w", encoding="utf-8") as f:
    f.write(page)
print("ok", len(entries), "entries; ranks", len(rank))
