#!/usr/bin/env python3
"""Gera assets/activity.svg: heatmap de contribuições + barra de linguagens (dados reais).

Uso: GH_TOKEN=... python3 scripts/activity.py [usuario] [saida]
Só biblioteca padrão. Cores acompanham o tema claro/escuro do GitHub.
Notebooks Jupyter ficam fora da conta de linguagens (as saídas inflam os bytes).
"""
import json
import os
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "PedroAlvimm"
OUT = sys.argv[2] if len(sys.argv) > 2 else "assets/activity.svg"
TOKEN = os.environ["GH_TOKEN"]
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
CORES = {"Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26",
         "CSS": "#663399", "Java": "#b07219", "Shell": "#89e051"}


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
    langs = {}
    for r in api(f"https://api.github.com/users/{USER}/repos?per_page=100"):
        if r["fork"]:
            continue
        for k, v in api(r["languages_url"]).items():
            if k != "Jupyter Notebook":
                langs[k] = langs.get(k, 0) + v
    return cal, langs


def level(c, peak):
    if c == 0:
        return 0
    r = c / max(peak, 1)
    return 1 if r <= .15 else 2 if r <= .35 else 3 if r <= .6 else 4


def build(cal, langs):
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    starts = [w["contributionDays"][0]["date"] for w in cal["weeks"]]
    days = [c for w in weeks for c in w]
    longest = cur = 0
    for c in days:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    active, peak, total = sum(1 for c in days if c), max(days or [0]), cal["totalContributions"]

    W = 1200
    step = (W - 2) / len(weeks)
    cell = step - 4
    y0 = 26
    p = []
    last = None
    for i, d in enumerate(starts):
        m = int(d[5:7])
        if m != last and i < len(starts) - 2:
            p.append(f'<text class="mu" x="{1 + i * step:.1f}" y="14" font-size="12">{MESES[m - 1]}</text>')
        last = m
    for i, w in enumerate(weeks):
        for j, c in enumerate(w):
            p.append(f'<rect class="l{level(c, peak)}" x="{1 + i * step:.1f}" y="{y0 + j * step:.1f}" width="{cell:.1f}" '
                     f'height="{cell:.1f}" rx="3" style="animation-delay:{i * .012:.3f}s"/>')
    hy = y0 + 7 * step
    p.append(f'<text class="mu" x="1" y="{hy + 26:.0f}" font-size="14">{total} contribuições no último ano  ·  '
             f'{active} dias ativos  ·  maior sequência: {longest} dias</text>')

    # barra de linguagens
    by = hy + 58
    tot = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    rest = tot - sum(v for _, v in top)
    rows = [(k, v / tot, CORES.get(k, "#8b949e")) for k, v in top] + ([("Outras", rest / tot, "#8b949e")] if rest else [])
    x = 1
    p.append(f'<clipPath id="bar"><rect x="1" y="{by:.0f}" width="{W - 2}" height="8" rx="4"/></clipPath><g clip-path="url(#bar)" class="grow">')
    for k, f, col in rows:
        p.append(f'<rect x="{x:.1f}" y="{by:.0f}" width="{(W - 2) * f + .5:.1f}" height="8" fill="{col}"/>')
        x += (W - 2) * f
    p.append('</g>')
    lx = 1
    for k, f, col in rows:
        label = f"{k} {f * 100:.0f}%"
        p.append(f'<circle cx="{lx + 5}" cy="{by + 30:.0f}" r="5" fill="{col}"/>'
                 f'<text class="fg" x="{lx + 16}" y="{by + 35:.0f}" font-size="13.5">{k} <tspan class="mu">{f * 100:.0f}%</tspan></text>')
        lx += len(label) * 7.6 + 40
    H = by + 50

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}" font-family="-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif">
<style>
svg{{--fg:#1f2328;--mu:#59636e;--l0:#eff2f5;--l1:#aceebb;--l2:#4ac26b;--l3:#2da44e;--l4:#116329}}
@media (prefers-color-scheme:dark){{svg{{--fg:#e6edf3;--mu:#8b949e;--l0:#151b23;--l1:#033a16;--l2:#196c2e;--l3:#2ea043;--l4:#56d364}}}}
.fg{{fill:var(--fg)}}.mu{{fill:var(--mu)}}
.l0{{fill:var(--l0)}}.l1{{fill:var(--l1)}}.l2{{fill:var(--l2)}}.l3{{fill:var(--l3)}}.l4{{fill:var(--l4)}}
rect[class^="l"]{{animation:in .5s ease-out backwards}}@keyframes in{{from{{opacity:0}}}}
.grow{{transform-box:fill-box;transform-origin:left;animation:grow 1.2s .4s ease-out backwards}}@keyframes grow{{from{{transform:scaleX(0)}}}}
</style>
{"".join(p)}
</svg>'''


if __name__ == "__main__":
    cal, langs = fetch()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build(cal, langs))
    print(f"ok: {OUT} ({cal['totalContributions']} contribuições)")
