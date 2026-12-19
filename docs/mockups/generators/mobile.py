"""Mockup: responsive main page. One markup; below the histogram's min width (1080px) chapters stack."""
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
PHOTOS = {
    "Unveiling America’s AI Action Plan": "t1", "Building AI Supercomputers": "t2",
    "Incentivizing AI Infrastructure Buildout": "t3", "Launching Fostering the Future Together": "t4",
    "Enabling a Nuclear Renaissance": "t5", "Unlocking Cures for Pediatric Cancer": "t6",
    "Setting a Bold, Decade-Long Course for American Leadership in Advanced Air Mobility": "t7",
    "Enabling a Meaningful and Sustained Presence on the Moon": "t8", "Advancing Manufacturing Innovation": "t9",
}
TOP_KEYS = ["AI Action Plan", "Genesis Mission", "Export", "Reactor", "Supersonic", "eVTOL",
            "Presence on the Moon", "6G", "Mineral", "Quantum"]
rank = {}
for n, key in enumerate(TOP_KEYS, 1):
    for e in entries:
        if key.lower() in e["title"].lower() and e["title"] not in rank:
            rank[e["title"]] = n
            break


def sq(e):
    color, pattern = CH[e["chapter"]]
    photo = PHOTOS.get(e["title"])
    r = rank.get(e["title"])
    cls = f"sq c-{color} {pattern}" + (" ph" if photo else "")
    style = f' style="background-image:url(/files/{photo}.jpg)"' if photo else ""
    num = f'<span class="rk">{r}</span>' if r else ""
    tip = (f'<span class="tip"><span class="tipk">{html.escape(e["subsection"])}</span>'
           f'<span class="tipt">{html.escape(e["title"])}</span></span>')
    return f'<a class="{cls}"{style} href="#" onclick="return false" title="{html.escape(e["title"])}">{num}{tip}</a>'


def histogram():
    cols = []
    for ch in ORDER:
        items = [e for e in entries if e["chapter"] == ch]
        cols.append(f'<section class="col"><div class="count">{len(items)}</div>'
                    f'<div class="stack">{"".join(sq(e) for e in items)}</div>'
                    f'<h3 class="clabel">{html.escape(ch)}</h3></section>')
    return f'<div class="histo">{"".join(cols)}</div>'


ARC = ('<svg class="arc" viewBox="0 0 250 12" aria-hidden="true">'
       '<path d="M1 11 Q125 -9 249 11" fill="none" stroke="#C9A55A" stroke-width="1.2" vector-effect="non-scaling-stroke"/></svg>')


def site():
    return f"""<div class="site">
 <div class="hdr"><div class="wm">Office of Science and Technology Policy{ARC}</div>
  <nav class="nav"><a href="#">Top Ten</a><a href="#">About</a><a class="pdf" href="#">Report (PDF)</a></nav></div>
 <div class="hero"><div><p class="kick">2025 · Year One</p><h1 class="h1">Science &amp; Technology Highlights</h1>
  <p class="dek">Wins throughout the national science and technology ecosystem during the first year of the second Trump Administration.</p></div>
  <div class="stat"><b>{len(entries)}</b>highlights across eight fields</div></div>
 <p class="how"><span class="wide">Each square is one highlight, grouped by chapter. Hover to read it; click to open it.</span><span class="narrow">Each square is one highlight. Tap one to open it.</span></p>
 {histogram()}
</div>"""


CSS = """<style>
@font-face{font-family:"Cinzel";src:url(/files/cinzel-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Source Serif 4";src:url(/files/source-serif-4-latin-400-italic.woff2) format("woff2");font-weight:400;font-style:italic}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"Public Sans";src:url(/files/public-sans-latin-600-normal.woff2) format("woff2");font-weight:600}
.mk-note{font-size:14px;margin:0 0 16px;max-width:900px;line-height:1.5}
.devices{display:flex;gap:26px;align-items:flex-start;flex-wrap:wrap}
.dev{flex:none}
.devlabel{font-size:12px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;margin:0 0 8px;opacity:.7}
.frame{container-type:inline-size;border:1px solid #444;overflow:hidden}
.f-phone{width:390px}.f-tablet{width:760px}.f-desk{width:1180px}
/* ---------- site (wide by default) ---------- */
.site{background:#FAF6EC;color:#0E1A2B;font-family:"Source Serif 4",Georgia,serif;padding:0 44px 36px}
.site a{color:inherit;text-decoration:none}
.hdr{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;padding-top:22px;border-bottom:1px solid #E6DDC6}
.wm{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:17px;letter-spacing:.06em;color:#1F3A60;text-transform:uppercase;padding-bottom:4px}
.arc{display:block;width:250px;height:12px;margin-top:6px}
.nav{display:flex;gap:26px;font-family:"Public Sans",system-ui,sans-serif;font-size:12px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;padding-bottom:20px;white-space:nowrap}
.nav a{color:#1F3A60}.nav a.pdf{border-bottom:1px solid #C9A55A}
.hero{display:grid;grid-template-columns:1fr 260px;gap:40px;align-items:end;padding-top:36px}
.kick{font-family:"Public Sans",system-ui,sans-serif;font-size:12px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#8C6A1E;margin:0 0 10px}
.h1{font-family:"Cinzel",Georgia,serif;font-weight:600;font-size:40px;line-height:1.08;letter-spacing:.02em;margin:0;text-transform:uppercase;max-width:640px}
.dek{font-size:18px;line-height:1.5;font-style:italic;color:#4B5568;margin:14px 0 0;max-width:640px}
.stat{font-family:"Public Sans",system-ui,sans-serif;font-size:13px;color:#4B5568;line-height:1.5;border-left:1px solid #E6DDC6;padding-left:18px}
.stat b{display:block;font-family:"Cinzel",Georgia,serif;font-size:44px;font-weight:600;color:#0E1A2B;line-height:1}
.how{font-family:"Public Sans",system-ui,sans-serif;font-size:12.5px;color:#4B5568;margin:26px 0 12px}
.how .narrow{display:none}
/* histogram: side-by-side columns, squares fill bottom-up */
.histo{display:flex;align-items:flex-end;gap:16px}
.col{display:flex;flex-direction:column;width:121px;flex:none}
.count{font-family:"Public Sans",system-ui,sans-serif;font-variant-numeric:tabular-nums;font-size:12px;color:#4B5568;margin-bottom:5px}
.stack{display:flex;flex-wrap:wrap-reverse;gap:3px;width:121px}
.clabel{margin:8px 0 0;padding-top:8px;border-top:1px solid #0E1A2B;min-height:40px;font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#4B5568;line-height:1.3}
/* squares */
.sq{width:28px;height:28px;box-sizing:border-box;border:1px solid #0E1A2B;position:relative;display:block;flex:none;background-color:#FAF6EC;background-size:cover;background-position:center}
.sq::before{content:"";position:absolute;inset:0;opacity:.8}
.c-red{--c:#D52B1E}.c-yellow{--c:#F2C200}.c-blue{--c:#1F4E9F}
.sq.solid::before{background:var(--c)}
.sq.hatch::before{background:repeating-linear-gradient(45deg,var(--c) 0 2.6px,transparent 2.6px 6px)}
.sq.dot::before{background:radial-gradient(circle,var(--c) 2.1px,transparent 2.5px) 0 0/6.5px 6.5px}
.sq .rk{position:absolute;left:0;top:0;z-index:2;width:12px;height:12px;display:flex;align-items:center;justify-content:center;font-family:"Public Sans",system-ui,sans-serif;font-weight:600;font-size:8.5px;color:#FAF6EC;background:#0E1A2B}
.tip{display:none;position:absolute;left:34px;bottom:0;width:240px;background:#FAF6EC;border:1px solid #0E1A2B;padding:9px 11px;z-index:10;color:#0E1A2B}
.sq:hover .tip{display:block}
.col:nth-last-child(-n+3) .tip{left:auto;right:34px}
.tipk{display:block;font-family:"Public Sans",system-ui,sans-serif;font-size:10.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:#4B5568}
.tipt{display:block;font-size:15px;line-height:1.3;margin-top:3px}
/* ---------- below the histogram's min width: stack by chapter ---------- */
@container (max-width: 1167px){
  .site{padding:0 20px 28px}
  .hdr{flex-direction:column;align-items:flex-start;gap:12px}
  .wm{font-size:14px;line-height:1.35}
  .arc{width:200px}
  .nav{gap:18px;padding-bottom:14px;font-size:11px}
  .hero{grid-template-columns:1fr;gap:16px;padding-top:24px}
  .h1{font-size:28px}
  .dek{font-size:16px}
  .stat{border-left:none;padding-left:0;display:flex;align-items:baseline;gap:8px}
  .stat b{display:inline;font-size:30px}
  .how .wide{display:none}.how .narrow{display:inline}
  .histo{flex-direction:column;align-items:stretch;gap:0;border-top:1px solid #0E1A2B}
  .col{width:auto;display:grid;grid-template-columns:1fr auto;grid-template-areas:"label count" "stack stack";align-items:baseline;padding:12px 0 16px;border-bottom:1px solid #E6DDC6}
  .clabel{grid-area:label;margin:0;padding:0;border:none;min-height:0}
  .count{grid-area:count;margin:0}
  .stack{grid-area:stack;width:auto;flex-wrap:wrap;margin-top:10px}
  .tip{display:none!important}
}
</style>"""

page = (CSS + '<h2>Mobile: chapters stack below the histogram\'s minimum width</h2>'
        '<p class="mk-note subtitle">One page, three widths. The side-by-side histogram needs about 1,080px '
        '(eight columns, four squares wide each). Narrower than that, each chapter becomes its own full-width block '
        'with its squares flowing left to right in report order, so the longest block is still the biggest chapter. '
        'Phones have no hover, so a tap goes straight to the highlight page. Tell me what\'s wrong or missing.</p>'
        '<div class="devices">'
        f'<div class="dev"><p class="devlabel">Phone · 390px</p><div class="frame f-phone">{site()}</div></div>'
        f'<div class="dev"><p class="devlabel">Tablet · 760px</p><div class="frame f-tablet">{site()}</div></div>'
        '</div><div class="dev" style="margin-top:26px"><p class="devlabel">Desktop · 1180px (unchanged)</p>'
        f'<div class="frame f-desk">{site()}</div></div>')
with open(out, "w", encoding="utf-8") as f:
    f.write(page)
print("ok")
