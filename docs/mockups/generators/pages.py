"""Mockup: a highlight page and the Top Ten page (0.8 overlay, corner rank tabs, real 2025 text)."""
import html
import json
import re
import sys

titles_path, flow_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
entries = [e for e in json.load(open(titles_path, encoding="utf-8")) if e["subsection"]]

# ---- text extraction (mockup quality) ----
raw = open(flow_path, encoding="utf-8").read().replace("\f", "\n")
raw = re.sub(r"\n\s*\d+\s*\n\s*TRUMP ADMINISTRATION SCIENCE & TECHNOLOGY HIGHLIGHTS: YEAR ONE\s*\n", "\n", raw)
CAPTIONS = {
    "t1": "President Trump signing executive orders at the launch of America's AI Action Plan. (July 23, 2025)",
    "t2": "",
    "t3": "President Trump and industry CEOs at the Pennsylvania Energy and Innovation Summit. (July 15, 2025)",
    "t4": "First Lady Melania Trump with military families at Camp Lejeune. (November 19, 2025)",
    "t5": "President Donald Trump signs executive orders regarding nuclear energy in the Oval Office. (May 23, 2025)",
    "t6": "President Donald Trump Signs an Executive Order to Accelerate Pediatric Cancer Research (September 30, 2025)",
    "t7": "OSTP Director Michael Kratsios delivering remarks at Advanced Air Mobility event at the Department of Transportation. (December 17, 2025)",
    "t8": "President Trump with OSTP Director Michael Kratsios and NASA Administrator Jared Isaacman at signing of “Ensuring American Space Superiority” Executive Order in the Oval Office. (December 18, 2025)",
    "t9": "President Trump visiting U.S. Steel Mon Valley Works-Irvin Plant. (May 30, 2025)",
}
flat = re.sub(r"\s+", " ", raw)
for c in CAPTIONS.values():
    if c:
        flat = flat.replace(c, " ")
pos = sorted((flat.index(e["title"] + ". "), e["title"]) for e in entries if (e["title"] + ". ") in flat)
TEXT = {}
for k, (p, t) in enumerate(pos):
    end = pos[k + 1][0] if k + 1 < len(pos) else len(flat)
    body = flat[p + len(t) + 2:end]
    body = re.split(r" (?:Highlights|“[^”]{20,300}” - )", body)[0]  # stop at next section's quote/heading
    TEXT[t] = body.strip()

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
TOP_KEYS = ["AI Action Plan", "Genesis Mission", "Export", "Reactor", "Supersonic", "eVTOL", "Presence on the Moon", "6G",
            "Mineral", "Quantum"]
rank = {}
for n, key in enumerate(TOP_KEYS, 1):
    for e in entries:
        if key.lower() in e["title"].lower() and e["title"] not in rank:
            rank[e["title"]] = n
            break
by_title = {e["title"]: e for e in entries}


def first_sentence(t):
    m = re.search(r"^(.{60,}?[a-z0-9\)”]\.)\s+[A-Z“]", t)
    return m.group(1) if m else t


def square(e, size_cls="", current=False):
    color, pattern = CH[e["chapter"]]
    photo = PHOTOS.get(e["title"])
    r = rank.get(e["title"])
    cls = f"sq {size_cls} c-{color} {pattern}" + (" ph" if photo else "") + (" cur" if current else "")
    style = f' style="background-image:url(/files/{photo}.jpg)"' if photo else ""
    num = f'<span class="rk">{r}</span>' if r and size_cls != "mini" else ""
    return f'<span class="{cls}"{style}>{num}</span>'


def mini_map(cur_title):
    cols = []
    for ch in ORDER:
        items = [e for e in entries if e["chapter"] == ch]
        rows = [items[i:i + 4] for i in range(0, len(items), 4)]
        rows_html = "".join('<div class="mrow">' + "".join(square(e, "mini", e["title"] == cur_title) for e in r)
                            + "</div>" for r in reversed(rows))
        cols.append(f'<div class="mcol">{rows_html}</div>')
    return f'<div class="mmap">{"".join(cols)}</div>'


ARC = ('<svg width="250" height="12" viewBox="0 0 250 12" aria-hidden="true">'
       '<path d="M1 11 Q125 -9 249 11" fill="none" stroke="#C9A55A" stroke-width="1.2"/></svg>')
HEADER = (f'<div class="hdr"><div class="wm">Office of Science and Technology Policy{ARC}</div>'
          '<nav class="nav"><a href="#">All highlights</a><a href="#">Top Ten</a><a href="#">About</a>'
          '<a class="pdf" href="#">Full report (PDF)</a></nav></div><div class="rule"></div>')
FOOTER = ('<div class="ftr"><span class="o">The White House</span>'
          '<span>Trump Administration Science &amp; Technology Highlights: Year One · January 2026</span></div>')

# ---- highlight page ----
h = by_title["Unveiling America’s AI Action Plan"]
ai = [e for e in entries if e["chapter"] == h["chapter"]]
i = ai.index(h)
prev_e, next_e = (ai[i - 1] if i else None), (ai[i + 1] if i + 1 < len(ai) else None)
photo = PHOTOS[h["title"]]
hl = f"""
<div class="site">{HEADER}
 <div class="hp">
  <div class="hp-main">
   <p class="kick"><span class="sw">{square(h, "sw")}</span>2025 · {html.escape(h["chapter"])} · {html.escape(h["subsection"])}</p>
   <h1 class="ht">{html.escape(h["title"])}</h1>
   <p class="toptag">Top Ten · No. {rank[h["title"]]}</p>
   <figure class="hfig"><img src="/files/f1.jpg" alt="{html.escape(h["title"])}"><figcaption>{html.escape(CAPTIONS[photo])}</figcaption></figure>
   <p class="body">{html.escape(TEXT[h["title"]])}</p>
   <div class="pn"><a href="#">{"← " + html.escape(prev_e["title"]) if prev_e else ""}</a><a href="#">{html.escape(next_e["title"]) + " →" if next_e else ""}</a></div>
  </div>
  <aside class="hp-side"><p class="sidek">Where it sits</p>{mini_map(h["title"])}
   <p class="sidenote">All {len(entries)} highlights; this one outlined. Each square links to its page.</p></aside>
 </div>{FOOTER}
</div>"""

# ---- top ten page ----
items = sorted(((r, by_title[t]) for t, r in rank.items()), key=lambda x: x[0])
rows = []
for r, e in items:
    ph = PHOTOS.get(e["title"])
    img = f'<img class="tt-img" src="/files/{ph}.jpg" alt="{html.escape(e["title"])}">' if ph else '<span class="tt-img none"></span>'
    rows.append(f'<a class="tt-row" href="#"><span class="tt-n">{r}</span>'
                f'<span class="tt-mid"><span class="tt-k">{square(e, "sw")}{html.escape(e["chapter"])} · {html.escape(e["subsection"])}</span>'
                f'<span class="tt-t">{html.escape(e["title"])}</span>'
                f'<span class="tt-x">{html.escape(first_sentence(TEXT.get(e["title"], "")))}</span></span>{img}</a>')
tt = f"""
<div class="site">{HEADER}
 <div class="tt-hero"><p class="kick">2025 · Year One</p><h1 class="h1">The Top Ten</h1>
  <p class="dek">Ten highlights chosen from the {len(entries)} in the report. <i>(Placeholder picks for this mockup.)</i></p></div>
 <div class="tt-list">{"".join(rows)}</div>{FOOTER}
</div>"""

CSS = """<style>
@font-face{font-family:"Cinzel";src:url(/files/cinzel-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-400-italic.woff2) format("woff2");font-weight:400;font-style:italic}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-600-normal.woff2) format("woff2");font-weight:600}
.mk-note{font-size:14px;margin:0 0 16px;max-width:860px;line-height:1.5}
.plabel{font-size:12px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;margin:30px 0 8px;opacity:.7}
.site{background:#FAF6EC;color:#0E1A2B;font-family:"Source Serif 4",Georgia,serif;min-width:1120px}
.site a{color:inherit;text-decoration:none}
.hdr{display:flex;justify-content:space-between;align-items:flex-end;padding:22px 44px 0}
.wm{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:17px;letter-spacing:.06em;color:#1F3A60;text-transform:uppercase}
.wm svg{display:block;margin-top:6px}
.nav{display:flex;gap:28px;font-family:"Public Sans",system-ui,sans-serif;font-size:12px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;padding-bottom:22px}
.nav a{color:#1F3A60}.nav a.pdf{border-bottom:1px solid #C9A55A}
.rule{height:1px;background:#E6DDC6;margin:0 44px}
.kick{display:flex;align-items:center;gap:10px;font-family:"Public Sans",system-ui,sans-serif;font-size:12px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#8C6A1E;margin:0 0 12px}
.h1{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:40px;line-height:1.08;letter-spacing:.02em;margin:0;text-transform:uppercase}
.dek{font-size:18px;line-height:1.5;font-style:italic;color:#4B5568;margin:12px 0 0}
.ftr{margin:44px 44px 0;padding:18px 0 26px;border-top:1px solid #E6DDC6;display:flex;justify-content:space-between;font-family:"Public Sans",system-ui,sans-serif;font-size:12px;color:#4B5568}
.ftr .o{font-family:"Cinzel",Georgia,serif;font-weight:600;letter-spacing:.06em;color:#1F3A60;text-transform:uppercase;font-size:13px}
/* squares */
.sq{width:28px;height:28px;box-sizing:border-box;border:1px solid #0E1A2B;position:relative;display:inline-block;flex:none;background-color:#FAF6EC;background-size:cover;background-position:center;vertical-align:middle}
.sq::before{content:"";position:absolute;inset:0;opacity:.8}
.c-red{--c:#D52B1E}.c-yellow{--c:#F2C200}.c-blue{--c:#1F4E9F}
.sq.solid::before{background:var(--c)}
.sq.hatch::before{background:repeating-linear-gradient(45deg,var(--c) 0 2.6px,transparent 2.6px 6px)}
.sq.dot::before{background:radial-gradient(circle,var(--c) 2.1px,transparent 2.5px) 0 0/6.5px 6.5px}
.sq .rk{position:absolute;left:0;top:0;z-index:2;width:12px;height:12px;display:flex;align-items:center;justify-content:center;font-family:"Public Sans",system-ui,sans-serif;font-weight:600;font-size:8.5px;color:#FAF6EC;background:#0E1A2B}
.sq.sw{width:16px;height:16px}
.sq.sw .rk{display:none}
.sq.mini{width:7px;height:7px;border-width:.5px}
.sq.mini.hatch::before{background:repeating-linear-gradient(45deg,var(--c) 0 1.2px,transparent 1.2px 2.8px)}
.sq.mini.dot::before{background:radial-gradient(circle,var(--c) .9px,transparent 1.1px) 0 0/3px 3px}
.sq.mini.cur{outline:2px solid #0E1A2B;outline-offset:1.5px;z-index:2}
/* highlight page */
.hp{display:grid;grid-template-columns:1fr 300px;gap:56px;padding:40px 44px 0}
.ht{font-family:"Source Serif 4",Georgia,serif;font-weight:600;font-size:38px;line-height:1.15;margin:0;max-width:700px}
.toptag{font-family:"Public Sans",system-ui,sans-serif;font-size:12px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;margin:14px 0 0;display:inline-block;border-top:1px solid #0E1A2B;border-bottom:1px solid #0E1A2B;padding:4px 0}
.hfig{margin:26px 0 0;max-width:700px}
.hfig img{display:block;width:100%;border:1px solid #0E1A2B}
.hfig figcaption{font-family:"Public Sans",system-ui,sans-serif;font-size:12.5px;line-height:1.45;color:#4B5568;margin-top:8px}
.body{font-size:19px;line-height:1.6;max-width:680px;margin:24px 0 0}
.pn{display:flex;justify-content:space-between;gap:24px;max-width:700px;margin-top:34px;padding-top:14px;border-top:1px solid #E6DDC6;font-family:"Public Sans",system-ui,sans-serif;font-size:13px;color:#1F3A60}
.hp-side{padding-top:4px}
.sidek{font-family:"Public Sans",system-ui,sans-serif;font-size:11px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#4B5568;margin:0 0 10px}
.mmap{display:flex;align-items:flex-end;gap:4px;border-bottom:1px solid #0E1A2B;padding-bottom:4px}
.mcol{display:flex;flex-direction:column;gap:1px}
.mrow{display:flex;gap:1px}
.sidenote{font-family:"Public Sans",system-ui,sans-serif;font-size:12px;color:#4B5568;line-height:1.45;margin-top:10px}
/* top ten */
.tt-hero{padding:40px 44px 10px}
.tt-list{margin:10px 44px 0;border-top:1px solid #0E1A2B}
.tt-row{display:grid;grid-template-columns:90px 1fr 210px;gap:28px;align-items:center;padding:18px 0;border-bottom:1px solid #E6DDC6}
.tt-n{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:46px;line-height:1;text-align:right;font-variant-numeric:tabular-nums}
.tt-k{display:flex;align-items:center;gap:9px;font-family:"Public Sans",system-ui,sans-serif;font-size:11px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#4B5568}
.tt-t{display:block;font-weight:600;font-size:22px;line-height:1.25;margin-top:6px}
.tt-x{display:block;font-size:15px;line-height:1.5;color:#4B5568;margin-top:6px}
.tt-img{width:210px;height:130px;object-fit:cover;border:1px solid #0E1A2B;display:block}
.tt-img.none{border:none}
</style>"""

page = (CSS + '<h2>Highlight page and Top Ten page, first pass</h2>'
        '<p class="mk-note subtitle">Real text and the real caption from the report. Squares use the 0.8 overlay, and Top Ten '
        'numbers are now a small corner tab. The Top Ten picks are still placeholders. Tell me what\'s wrong or missing on either page.</p>'
        '<div class="plabel">Highlight page</div>' + hl +
        '<div class="plabel">Top Ten page</div>' + tt)
with open(out, "w", encoding="utf-8") as f:
    f.write(page)
print("text found for", len(TEXT), "of", len(entries))
print("AI Action Plan text:", TEXT["Unveiling America’s AI Action Plan"][:120], "...", TEXT["Unveiling America’s AI Action Plan"][-80:])
for r, e in items:
    print(r, e["title"], "|", first_sentence(TEXT.get(e["title"], ""))[:90])
