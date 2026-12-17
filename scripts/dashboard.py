#!/usr/bin/env python3
"""Gera assets/dashboard.svg: stack, heatmap de contribuições e Top Linguagens com dados reais.

Uso: GH_TOKEN=... python3 scripts/dashboard.py [usuario] [saida]
Só usa a biblioteca padrão do Python. Notebooks Jupyter ficam fora da conta de linguagens
(as saídas dos notebooks inflam o número de bytes).
"""
import html
import json
import os
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "PedroAlvimm"
OUT = sys.argv[2] if len(sys.argv) > 2 else "assets/dashboard.svg"
TOKEN = os.environ["GH_TOKEN"]
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
STACK = [
    ("Linguagens", ["Python", "TypeScript", "JavaScript", "Java", "SQL", "HTML5/CSS3"]),
    ("Frontend", ["React", "Vite", "Tailwind CSS", "Leaflet", "Streamlit"]),
    ("Backend & Dados", ["Django", "FastAPI", "Django REST", "SQLAlchemy", "PyTorch"]),
    ("DevOps & Ferramentas", ["Git", "GitHub Actions", "Linux/Shell", "Pytest", "VS Code"]),
]
CORES = {"Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#663399",
         "Java": "#b07219", "Shell": "#89e051", "PowerShell": "#012456"}


def api(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers={"Authorization": "bearer " + TOKEN, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{'
         'totalContributions weeks{contributionDays{date contributionCount}}}}}}')
    cal = api("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})
    cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    repos = [r for r in api(f"https://api.github.com/users/{USER}/repos?per_page=100") if not r["fork"]]
    langs = {}
    for r in repos:
        for k, v in api(r["languages_url"]).items():
            if k != "Jupyter Notebook":
                langs[k] = langs.get(k, 0) + v
    return cal, len(repos), langs


def pills(x0, y0, items, maxw):
    out, x, y = [], x0, y0
    for i, t in enumerate(items):
        w = len(t) * 7.6 + 22
        if x + w > x0 + maxw:
            x, y = x0, y + 33
        out.append(f'<g class="pl" style="animation-delay:{i * .07:.2f}s">'
                   f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="26" rx="13" fill="#0d1117" stroke="#30363d"/>'
                   f'<text x="{x + w / 2:.0f}" y="{y + 17.5}" font-size="13.5" fill="#e6edf3" text-anchor="middle">'
                   f'{html.escape(t)}</text></g>')
        x += w + 7
    return "".join(out)


def color(c, peak):
    if c == 0:
        return "#161b22"
    r = c / max(peak, 1)
    for lim, col in ((.1, "#0e4429"), (.25, "#006d32"), (.45, "#26a641"), (.7, "#39d353"), (.9, "#2dd4bf")):
        if r <= lim:
            return col
    return "#22d3ee"


def build(cal, nrepos, langs):
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    starts = [w["contributionDays"][0]["date"] for w in cal["weeks"]]
    days = [c for w in weeks for c in w]
    longest = cur = 0
    for c in days:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    active, peak, total = sum(1 for c in days if c), max(days or [0]), cal["totalContributions"]

    p = ['<text x="4" y="24" class="h">🛠️ Tecnologias &amp; Stack Principal</text>']
    for i, (lab, items) in enumerate(STACK):
        gx, gy = (4 if i % 2 == 0 else 420), (60 if i < 2 else 154)
        p.append(f'<text x="{gx}" y="{gy}" class="g">{html.escape(lab)}</text>')
        p.append(pills(gx, gy + 10, items, 392))

    hy = 272
    p.append(f'<text x="4" y="{hy}" class="h">📈 Atividade de Contribuições no GitHub</text>')
    cell, step, x0, y0 = 12, 15, 4, hy + 34
    last = None
    for i, d in enumerate(starts):
        m = int(d[5:7])
        if m != last and i < len(starts) - 2:
            p.append(f'<text x="{x0 + i * step}" y="{y0 - 8}" class="m">{MESES[m - 1]}</text>')
        last = m
    for i, w in enumerate(weeks):
        for j, c in enumerate(w):
            p.append(f'<rect x="{x0 + i * step}" y="{y0 + j * step}" width="{cell}" height="{cell}" rx="2.5" '
                     f'fill="{color(c, peak)}" class="c" style="animation-delay:{i * .015:.3f}s"/>')
    hw = len(weeks) * step
    p.append(f'<clipPath id="hm"><rect x="{x0}" y="{y0}" width="{hw}" height="{7 * step}"/></clipPath>')
    p.append(f'<g clip-path="url(#hm)"><rect class="sweep" x="-160" y="{y0}" width="160" height="{7 * step}" fill="url(#sw)"/></g>')
    p.append(f'<text x="4" y="{y0 + 7 * step + 26}" font-size="14.5" fill="#8b949e">{total} contribuições no último ano • '
             f'{active} dias ativos • Maior sequência: {longest} dias • Pico: {peak} em um dia</text>')

    # caixa Top Linguagens
    bx, by, bw = 846, 14, 350
    tot = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:4]
    rest = tot - sum(v for _, v in top)
    rows = [(k, v / tot, CORES.get(k, "#8b949e")) for k, v in top]
    if rest > 0:
        rows.append(("Outras", rest / tot, "#a78bfa"))
    b = [f'<rect x="{bx}" y="{by}" width="{bw}" height="432" rx="10" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>',
         f'<text x="{bx + 20}" y="{by + 36}" font-size="17" font-weight="600" fill="#e6edf3">Top Linguagens</text>']
    for i, (k, f, col) in enumerate(rows):
        y = by + 70 + i * 44
        b.append(f'<circle cx="{bx + 26}" cy="{y - 5}" r="5" fill="{col}"/>'
                 f'<text x="{bx + 38}" y="{y}" font-size="14" fill="#e6edf3">{k}</text>'
                 f'<text x="{bx + bw - 20}" y="{y}" font-size="14" fill="#8b949e" text-anchor="end">{f * 100:.0f}%</text>'
                 f'<rect x="{bx + 20}" y="{y + 9}" width="{bw - 40}" height="6" rx="3" fill="#21262d"/>'
                 f'<rect x="{bx + 20}" y="{y + 9}" width="{max((bw - 40) * f, 6):.1f}" height="6" rx="3" fill="{col}" '
                 f'class="bar" style="animation-delay:{.3 + i * .15:.2f}s"/>')
    sy = by + 70 + len(rows) * 44 + 14
    b.append(f'<line x1="{bx + 20}" y1="{sy - 18}" x2="{bx + bw - 20}" y2="{sy - 18}" stroke="#21262d"/>')
    for i, (k, v) in enumerate([("Contribuições (ano):", f"{total}"), ("Repositórios próprios:", f"{nrepos}"),
                                ("Dias ativos:", f"{active}"), ("Maior sequência:", f"{longest} dias")]):
        y = sy + 6 + i * 25
        b.append(f'<text x="{bx + 20}" y="{y}" font-size="14" fill="#8b949e">{k}</text>'
                 f'<text x="{bx + bw - 20}" y="{y}" font-size="15" font-weight="700" fill="#e6edf3" text-anchor="end">{v}</text>')
    b.append(f'<text x="{bx + 20}" y="{by + 420}" font-size="10.5" fill="#6e7681">Linguagens por bytes nos repositórios, sem notebooks.</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1232" height="476" viewBox="0 0 1232 476" font-family="'Segoe UI', Roboto, Helvetica, Arial, sans-serif">
<defs><linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="#e6edf3" stop-opacity="0"/><stop offset=".5" stop-color="#e6edf3" stop-opacity=".22"/><stop offset="1" stop-color="#e6edf3" stop-opacity="0"/></linearGradient></defs>
<style>
.h{{font-size:21px;font-weight:600;fill:#e6edf3}}.g{{font-size:14px;fill:#8b949e}}.m{{font-size:11.5px;fill:#8b949e}}
.pl{{animation:fd .5s ease-out backwards}}.c{{animation:fd .4s ease-out backwards}}
@keyframes fd{{from{{opacity:0}}}}
.sweep{{animation:sweep 4.5s ease-in-out infinite}}@keyframes sweep{{0%{{transform:translateX(0)}}70%,100%{{transform:translateX(1000px)}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:bar 1.4s ease-out backwards}}@keyframes bar{{from{{transform:scaleX(0)}}}}
</style>
<rect x="1" y="1" width="1230" height="474" rx="14" fill="#010409" stroke="#30363d"/>
<g transform="translate(16 14)">
{"".join(p)}
{"".join(b)}
</g>
</svg>'''


if __name__ == "__main__":
    cal, n, langs = fetch()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build(cal, n, langs))
    print(f"ok: {OUT} ({cal['totalContributions']} contribuições, {n} repos)")
