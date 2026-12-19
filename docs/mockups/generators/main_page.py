"""Generate the main-page mockup fragment (option A colors, real 2025 titles) for the brainstorm companion."""
import html
import json
import sys

titles_path, out = sys.argv[1], sys.argv[2]
entries = [e for e in json.load(open(titles_path, encoding="utf-8")) if e["subsection"]]  # drop intro false positive

# chapter -> (short key, color family, pattern)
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

# Report photos, matched to the highlight on the same page
PHOTOS = {
    "Launching the Genesis Mission to Leverage AI for Science": "t1",
    "Building AI Supercomputers": "t2",
    "Incentivizing AI Infrastructure Buildout": "t3",
    "Launching Fostering the Future Together": "t4",
    "Accelerating Advanced Reactor Testing": "t5",
    "Advancing Critical Research to Drive Health Innovation": "t6",
    "Advancing National UAS Leadership": "t7",
    "Enabling a Meaningful and Sustained Presence on the Moon": "t8",
    "Advancing Manufacturing Innovation": "t9",
}

# Placeholder top-ten picks for the mockup only (first title matching each keyword)
TOP_KEYS = ["AI Action Plan", "Genesis Mission", "Export", "Reactor", "Supersonic", "Drone", "Moon", "6G",
            "Mineral", "Quantum"]
rank = {}
for n, key in enumerate(TOP_KEYS, 1):
    for e in entries:
        if key.lower() in e["title"].lower() and e["title"] not in rank:
            rank[e["title"]] = n
            break

PER_ROW = 4


def sq(e):
    color, pattern = CH[e["chapter"]]
    t = html.escape(e["title"])
    sub = html.escape(e["subsection"])
    photo = PHOTOS.get(e["title"])
    r = rank.get(e["title"])
    cls = f"sq c-{color} " + ("ph" if photo else pattern) + (" top" if r else "")
    style = f' style="background-image:url(/files/{photo}.jpg)"' if photo else ""
    num = f'<span class="rk">{r}</span>' if r else ""
    tipimg = f'<img src="/files/{photo}.jpg" alt="">' if photo else ""
    toptag = f'<span class="tiptop">Top Ten · No. {r}</span>' if r else ""
    return (f'<a class="{cls}"{style} href="#" onclick="return false">{num}'
            f'<span class="tip">{tipimg}<span class="tipk">{sub}</span>{toptag}<span class="tipt">{t}</span></span></a>')


cols = []
for ch in ORDER:
    items = [e for e in entries if e["chapter"] == ch]
    rows = [items[i:i + PER_ROW] for i in range(0, len(items), PER_ROW)]
    rows_html = "".join('<div class="row">' + "".join(sq(e) for e in r) + "</div>" for r in reversed(rows))
    cols.append(f'<div class="col"><div class="count">{len(items)}</div><div class="stack">{rows_html}</div>'
                f'<div class="clabel">{html.escape(ch)}</div></div>')
total = len(entries)

CSS = """<style>
@font-face{font-family:"Cinzel";src:url(/files/cinzel-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-400-italic.woff2) format("woff2");font-weight:400;font-style:italic}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-600-normal.woff2) format("woff2");font-weight:600}
.mk-note{font-size:14px;margin:0 0 14px;max-width:820px;line-height:1.5}
.site{background:#FAF6EC;color:#0E1A2B;font-family:"Source Serif 4",Georgia,serif;min-width:1120px}
.site a{color:inherit}
.hdr{display:flex;justify-content:space-between;align-items:flex-end;padding:22px 44px 0}
.wm{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:17px;letter-spacing:.06em;color:#1F3A60;text-transform:uppercase}
.wm svg{display:block;margin-top:6px}
.nav{display:flex;gap:28px;font-family:"Public Sans",system-ui,sans-serif;font-size:12px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;padding-bottom:22px}
.nav a{text-decoration:none;color:#1F3A60}
.nav a.pdf{border-bottom:1px solid #C9A55A}
.rule{height:1px;background:#E6DDC6;margin:0 44px}
.hero{padding:40px 44px 8px;display:grid;grid-template-columns:1fr 300px;gap:40px;align-items:end}
.kick{font-family:"Public Sans",system-ui,sans-serif;font-size:12px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#8C6A1E;margin:0 0 10px}
.h1{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:40px;line-height:1.08;letter-spacing:.02em;margin:0;text-transform:uppercase}
.dek{font-size:18px;line-height:1.5;font-style:italic;color:#4B5568;margin:14px 0 0;max-width:640px}
.stat{font-family:"Public Sans",system-ui,sans-serif;font-size:13px;color:#4B5568;line-height:1.6;border-left:1px solid #E6DDC6;padding-left:18px}
.stat b{display:block;font-family:"Cinzel",Georgia,serif;font-size:44px;font-weight:600;color:#0E1A2B;line-height:1;font-variant-numeric:tabular-nums}
.how{font-family:"Public Sans",system-ui,sans-serif;font-size:12.5px;color:#4B5568;padding:26px 44px 12px}
.histo{display:flex;align-items:flex-end;gap:16px;padding:0 44px;position:relative}
.col{display:flex;flex-direction:column;width:124px}
.count{font-family:"Public Sans",system-ui,sans-serif;font-variant-numeric:tabular-nums;font-size:12px;color:#4B5568;margin-bottom:5px}
.stack{display:flex;flex-direction:column;gap:3px}
.row{display:flex;gap:3px}
.sq{width:28px;height:28px;box-sizing:border-box;border:1px solid #0E1A2B;position:relative;display:block;flex:none;text-decoration:none}
.c-red{--c:#D52B1E}.c-yellow{--c:#F2C200}.c-blue{--c:#1F4E9F}
.sq.solid{background:var(--c)}
.sq.hatch{background:repeating-linear-gradient(45deg,var(--c) 0 2.6px,#FAF6EC 2.6px 6px)}
.sq.dot{background:#FAF6EC radial-gradient(circle,var(--c) 2.1px,transparent 2.5px) 0 0/6.5px 6.5px}
.sq.ph{background-size:cover;background-position:center;box-shadow:inset 0 0 0 3px var(--c)}
.sq .rk{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:14px;color:#0E1A2B;background:#FAF6EC;margin:4px;border:1px solid #0E1A2B}
.sq:hover,.sq:focus{outline:2px solid #0E1A2B;outline-offset:2px;z-index:5}
.tip{display:none;position:absolute;left:34px;bottom:0;width:250px;background:#FAF6EC;border:1px solid #0E1A2B;padding:10px 12px;z-index:10;color:#0E1A2B}
.sq:hover .tip,.sq:focus .tip{display:block}
.col:nth-last-child(-n+3) .tip{left:auto;right:34px}
.tip img{display:block;width:100%;margin-bottom:8px}
.tipk{display:block;font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#4B5568}
.tiptop{display:block;font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#8C6A1E;margin-top:2px}
.tipt{display:block;font-family:"Source Serif 4",Georgia,serif;font-size:15px;line-height:1.3;margin-top:4px}
.base{height:1px;background:#0E1A2B;margin:8px 44px 0}
.clabels{display:flex;gap:16px;padding:8px 44px 0}
.clabel{font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#4B5568;line-height:1.3;width:124px}
.legend{display:flex;flex-wrap:wrap;gap:8px 26px;padding:22px 44px 0;font-family:"Public Sans",system-ui,sans-serif;font-size:12px;color:#4B5568}
.legend span.i{display:flex;align-items:center;gap:8px}
.legend .sw{width:14px;height:14px;border:1px solid #0E1A2B;box-sizing:border-box}
.legend b{color:#0E1A2B;font-weight:600}
.ftr{margin:40px 44px 0;padding:18px 0 26px;border-top:1px solid #E6DDC6;display:flex;justify-content:space-between;font-family:"Public Sans",system-ui,sans-serif;font-size:12px;color:#4B5568}
.ftr .o{font-family:"Cinzel",Georgia,serif;font-weight:600;letter-spacing:.06em;color:#1F3A60;text-transform:uppercase;font-size:13px}
</style>"""

ARC = ('<svg width="250" height="12" viewBox="0 0 250 12" aria-hidden="true">'
       '<path d="M1 11 Q125 -9 249 11" fill="none" stroke="#C9A55A" stroke-width="1.2"/></svg>')

legend = (
    '<div class="legend">'
    '<span class="i"><span class="sw" style="background:#1F4E9F"></span><b>Blue</b> AI · Quantum (hatched) · Space (dotted)</span>'
    '<span class="i"><span class="sw" style="background:#D52B1E"></span><b>Red</b> Biotechnology &amp; Health · Transportation (hatched) · Manufacturing &amp; Materials (dotted)</span>'
    '<span class="i"><span class="sw" style="background:#F2C200"></span><b>Yellow</b> Nuclear · Spectrum &amp; 6G (hatched)</span>'
    '<span class="i"><span class="sw" style="background:#FAF6EC;display:flex;align-items:center;justify-content:center;font-family:Cinzel,serif;font-size:9px;color:#0E1A2B">1</span><b>Numbered</b> a Top Ten highlight</span>'
    '</div>')

page = f"""{CSS}
<h2>Main page, first pass</h2>
<p class="mk-note subtitle">The 2025 edition's front page with real titles. Hover any square to see it, including the photo where there is one.
The ten numbered squares are <b>placeholder</b> picks so you can see how the Top Ten would show here; you'll choose the real ones.
Tell me what's wrong or missing.</p>
<div class="site">
  <div class="hdr"><div class="wm">Office of Science and Technology Policy{ARC}</div>
    <nav class="nav"><a href="#">Top Ten</a><a href="#">About</a><a class="pdf" href="#">Full report (PDF)</a></nav></div>
  <div class="rule"></div>
  <div class="hero"><div><p class="kick">2025 · Year One</p>
    <h1 class="h1">Science &amp; Technology<br>Highlights</h1>
    <p class="dek">Wins throughout the national science and technology ecosystem during the first year of the second Trump Administration.</p></div>
    <div class="stat"><b>{total}</b>highlights across eight fields, each one a square below.</div></div>
  <div class="how">Each square is one highlight, grouped by chapter in report order. Hover to read it; click to open it.</div>
  <div class="histo">{''.join(c.split('<div class="clabel">')[0] + '</div>' for c in cols)}</div>
  <div class="base"></div>
  <div class="clabels">{''.join('<div class="clabel">' + html.escape(ch) + '</div>' for ch in ORDER)}</div>
  {legend}
  <div class="ftr"><span class="o">The White House</span><span>Trump Administration Science &amp; Technology Highlights: Year One · January 2026 · 66 pages</span></div>
</div>
"""
with open(out, "w", encoding="utf-8") as f:
    f.write(page)
print("ranks:", rank)
