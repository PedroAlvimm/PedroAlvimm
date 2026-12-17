#!/usr/bin/env python3
"""Gera assets/vitality.svg: heatmap de contribuições com linha de ECG + painel de performance.

Uso: GH_TOKEN=... python3 scripts/vitality.py [usuario] [saida]
Só usa a biblioteca padrão do Python.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "PedroAlvimm"
OUT = sys.argv[2] if len(sys.argv) > 2 else "assets/vitality.svg"
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def fetch():
    q = {"query": 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{'
                  'totalContributions weeks{contributionDays{date contributionCount}}}}}}',
         "variables": {"u": USER}}
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(q).encode(),
                                 headers={"Authorization": "bearer " + os.environ["GH_TOKEN"],
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]], \
        [w["contributionDays"][0]["date"] for w in cal["weeks"]]


def stats(weeks):
    days = [c for w in weeks for c in w]
    longest = cur = 0
    for c in days:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    return {"active": sum(1 for c in days if c), "longest": longest, "peak": max(days or [0])}


def color(c, peak):
    if c == 0:
        return "#132b2c"
    r = c / max(peak, 1)
    for lim, col in ((.12, "#166534"), (.25, "#22c55e"), (.45, "#86efac"), (.65, "#facc15"), (.85, "#fb923c")):
        if r <= lim:
            return col
    return "#f97316"


def build(total, weeks, starts):
    s = stats(weeks)
    cell, gap, x0, y0 = 12, 3, 52, 74
    step = cell + gap
    parts = []
    peak = s["peak"]
    # meses
    last = None
    for i, d in enumerate(starts):
        m = int(d[5:7])
        if m != last:
            if i < len(starts) - 2:
                parts.append(f'<text x="{x0 + i * step}" y="{y0 - 10}" class="lb">{MESES[m - 1]}</text>')
            last = m
    for j, n in ((1, "Seg"), (3, "Qua"), (5, "Sex")):
        parts.append(f'<text x="{x0 - 36}" y="{y0 + j * step + 9}" class="lb">{n}</text>')
    # células
    for i, w in enumerate(weeks):
        for j, c in enumerate(w):
            parts.append(f'<rect x="{x0 + i * step}" y="{y0 + j * step}" width="{cell}" height="{cell}" rx="2.5" '
                         f'fill="{color(c, peak)}" style="animation-delay:{i * 0.018:.3f}s"/>')
    # linha de ECG puxada pelo total semanal
    base = y0 + 3.5 * step
    wk = [sum(w) for w in weeks]
    mx = max(wk or [1]) or 1
    pts = [f"M{x0} {base:.1f}"]
    for i, t in enumerate(wk):
        cx = x0 + i * step + cell / 2
        if t:
            a = 8 + 38 * (t / mx)
            pts.append(f"L{cx - 4:.1f} {base:.1f} L{cx - 2:.1f} {base + a * .25:.1f} L{cx:.1f} {base - a:.1f} "
                       f"L{cx + 2.5:.1f} {base + a * .45:.1f} L{cx + 4.5:.1f} {base:.1f}")
        else:
            pts.append(f"L{cx + 4.5:.1f} {base:.1f}")
    pts.append(f"L{x0 + len(weeks) * step:.1f} {base:.1f}")
    ecg = " ".join(pts)
    W_heat = x0 + len(weeks) * step
    cap = (f'{total} contribuições no último ano  •  {s["active"]} dias ativos  •  '
           f'Maior sequência: {s["longest"]} dias  •  Pico: {peak} em um dia')

    # painel
    px, cy = 862, 168
    ccx = px + 88
    rings = [("Contribuições", f"{total}", min(total / 500, 1), "#4ade80"),
             ("Dias ativos", f"{s['active']}", s["active"] / 365, "#22d3ee"),
             ("Maior sequência", f"{s['longest']} dias", min(s["longest"] / 30, 1), "#facc15"),
             ("Pico diário", f"{peak}", min(peak / 50, 1), "#f97316")]
    rp = []
    for k, (lab, val, f, col) in enumerate(rings):
        r = 72 - k * 15
        circ = 2 * 3.14159 * r
        rp.append(f'<circle cx="{ccx}" cy="{cy}" r="{r}" fill="none" stroke="#163533" stroke-width="10"/>')
        rp.append(f'<circle cx="{ccx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="10" stroke-linecap="round" '
                  f'stroke-dasharray="{circ * f:.1f} {circ:.1f}" transform="rotate(-90 {ccx} {cy})" class="ring" '
                  f'style="--c:{circ:.1f};animation-delay:{.3 + k * .25:.2f}s" filter="url(#g)"/>')
        ly = 92 + k * 46
        rp.append(f'<g class="fd" style="animation-delay:{1 + k * .25:.2f}s">'
                  f'<path d="M{ccx + r * .7:.0f} {cy - r * .7 if k < 2 else cy + r * .5:.0f} L{px + 178} {ly - 4} H{px + 188}" fill="none" stroke="{col}" stroke-opacity=".7"/>'
                  f'<text x="{px + 194}" y="{ly}" class="k">{lab}:</text>'
                  f'<text x="{px + 194}" y="{ly + 21}" class="v" fill="{col}">{val}</text></g>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300" font-family="'Segoe UI', Roboto, Helvetica, Arial, sans-serif">
<defs>
<filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="#22c55e"/><stop offset=".55" stop-color="#4ade80"/><stop offset=".78" stop-color="#facc15"/><stop offset="1" stop-color="#f97316"/></linearGradient>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0e2226"/><stop offset="1" stop-color="#0a191c"/></linearGradient>
</defs>
<style>
.lb{{font-size:12px;fill:#94a3b8}}
rect[rx="2.5"]{{animation:pop .5s ease-out backwards}}
@keyframes pop{{from{{opacity:0}}to{{opacity:1}}}}
.ecg{{stroke-dasharray:2600;stroke-dashoffset:2600;animation:ecg 6s linear infinite}}
@keyframes ecg{{0%{{stroke-dashoffset:2600}}75%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:0;opacity:0}}}}
.dot{{animation:blink 1.2s infinite}}@keyframes blink{{50%{{opacity:.3}}}}
.ring{{animation:ring 2s ease-out backwards}}@keyframes ring{{from{{stroke-dasharray:0 var(--c)}}}}
.fd{{animation:pop .6s ease-out backwards}}
.hb{{animation:hb 1s infinite;transform-origin:{ccx}px {cy}px}}
@keyframes hb{{15%{{transform:scale(1.2)}}30%{{transform:scale(1)}}45%{{transform:scale(1.12)}}60%{{transform:scale(1)}}}}
.k{{font-size:13px;fill:#cbd5e1}}.v{{font-size:19px;font-weight:700}}
</style>
{"".join(parts)}
<path d="{ecg}" fill="none" stroke="#0a191c" stroke-width="6" opacity=".55"/>
<path class="ecg" d="{ecg}" fill="none" stroke="url(#ln)" stroke-width="2.6" stroke-linejoin="round" filter="url(#g)"/>
<text x="{x0 - 36}" y="{y0 + 7 * step + 40}" font-size="14" fill="#cbd5e1">{cap}</text>
<circle class="dot" cx="{W_heat - 8}" cy="{y0 + 7 * step + 35}" r="5" fill="#4ade80"/>
<rect x="{px}" y="14" width="334" height="272" rx="12" fill="url(#bg)" stroke="#2f5452" stroke-width="1.5"/>
<text x="{px + 20}" y="46" font-size="15" font-weight="600" fill="#f1f5f9">Painel de Performance do {USER}</text>
{"".join(rp)}
<g class="hb"><circle cx="{ccx}" cy="{cy}" r="12" fill="#f97316" filter="url(#g)"/><circle cx="{ccx}" cy="{cy}" r="5" fill="#0a191c"/></g>
</svg>'''


if __name__ == "__main__":
    total, weeks, starts = fetch()
    svg = build(total, weeks, starts)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"ok: {OUT} ({total} contribuições)")
