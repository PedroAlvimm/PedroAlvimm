#!/usr/bin/env python3
"""Gera todas as peças do README em versão escura e clara (assets/*.svg e assets/*-light.svg).

Uso: GH_TOKEN=... python3 scripts/build.py [usuario]
Só usa a biblioteca padrão. Sem GH_TOKEN, usa CONTRIB_FALLBACK para o número de contribuições
e desenha o heatmap vazio.
"""
import html
import json
import os
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "PedroAlvimm"
OUT = "assets"
SERIF = "Georgia, 'Iowan Old Style', 'Times New Roman', serif"
SANS = "-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

THEMES = {
    "dark": dict(bg="#0d1117", card="#151b23", bd="#30363d", fg="#e6edf3", mu="#8b949e", ac="#2dd4bf", acfg="#04201c",
                 glow="#2dd4bf", hero1="#0a1214", hero2="#0d1117",
                 l=["#151b23", "#0b3b36", "#0f766e", "#14b8a6", "#5eead4"]),
    "light": dict(bg="#ffffff", card="#f6f8fa", bd="#d0d7de", fg="#1f2328", mu="#59636e", ac="#0f766e", acfg="#ffffff",
                  glow="#14b8a6", hero1="#f0fbf9", hero2="#f6f8fa",
                  l=["#eff2f5", "#c5f0e8", "#5eead4", "#14b8a6", "#0f766e"]),
}

# ---------------------------------------------------------------- conteúdo
PILLS = [("portfolio", "Portfólio ↗", True), ("linkedin", "LinkedIn", False), ("email", "E-mail", False)]
KPIS = [
    ("verificaai", "RESIDÊNCIA EM IA", "214 testes", "VerificaAI", "suíte automatizada com Pytest"),
    ("rota", "ROTA SEGURA", "2.490 km", "rota planejada", "3 dias · funciona offline"),
    ("vigia", "VIGIA DE PASSAGENS", "24h", "monitoramento", "alertas no Telegram"),
    ("year", "GITHUB", None, "contribuições", "nos últimos 365 dias"),
]
ABOUT = ["Residente em IA e pós-graduando em Ciência de Dados e IA. Construo software com Python e ML.",
         "Formado em Educação Física, estudante de Análise e Desenvolvimento de Sistemas na UCB."]
PROJECTS = [
    ("verificaai", "RESIDÊNCIA EM IA", "VerificaAI",
     ["Checa informações em português com coleta,", "análise por NLP (BERTimbau) e trilha auditável."],
     "214 testes · 28 commits", "Python · Django · FastAPI · PyTorch"),
    ("rota", "AUTORAL", "Rota Segura",
     ["Planeja a viagem Brasília → João Pessoa pela luz", "do dia: mapa, saídas, almoço, pernoite e alertas."],
     "2.490 km · 3 dias · PWA", "TypeScript · React · Vite · Leaflet"),
    ("vigia", "AUTORAL", "Vigia de Passagens",
     ["Vigia o Google Voos 24h e avisa no Telegram", "quando aparece passagem abaixo da meta."],
     "24h · Windows, Mac e Linux", "Python · Telegram Bot · Shell"),
    ("sorteio", "AUTORAL", "Sorteio FIFA Offline",
     ["Sorteia times de futebol equilibrados sem", "internet, com validações e dados locais."],
     "29 testes · 100% offline", "JavaScript · HTML · CSS · Node Test"),
]
EDU = [
    ("Análise e Desenvolvimento de Sistemas", "Universidade Católica de Brasília", "Graduação em andamento.", "atual"),
    ("Residência em Inteligência Artificial", "Projetos aplicados", "VerificaAI e detecção de fake news, com NLP em português.", "atual"),
    ("Pós-graduação em Ciência de Dados e IA", "Especialização", "Machine Learning, estatística e engenharia de dados.", "em andamento"),
    ("Educação Física", "Formação concluída", "Base em fisiologia, treino e movimento humano.", "concluído"),
]
STACK = [
    ("BACKEND", "Python · Django · FastAPI · Django REST · SQLAlchemy · Java"),
    ("FRONTEND", "TypeScript · JavaScript · React · Vite · Tailwind · Leaflet"),
    ("IA & DADOS", "PyTorch · Transformers · Jupyter · SQL"),
    ("FERRAMENTAS", "Git · GitHub Actions · Linux/Shell · Pytest"),
]


# ---------------------------------------------------------------- dados
def fetch_calendar():
    token = os.environ.get("GH_TOKEN")
    if not token:
        return int(os.environ.get("CONTRIB_FALLBACK", "0")), [[0] * 7 for _ in range(53)], []
    q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{'
         'totalContributions weeks{contributionDays{date contributionCount}}}}}}')
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                                 headers={"Authorization": "bearer " + token})
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks, [w["contributionDays"][0]["date"] for w in cal["weeks"]]


# ---------------------------------------------------------------- helpers
def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{SANS}">'
            f'<style>.in{{animation:in .7s ease-out backwards}}@keyframes in{{from{{opacity:0}}}}{style}</style>{body}</svg>')


def e(s):
    return html.escape(s)


def write(name, theme, content):
    suffix = "" if theme == "dark" else "-light"
    with open(f"{OUT}/{name}{suffix}.svg", "w", encoding="utf-8") as f:
        f.write(content)


def box(w, h, t, fill=None):
    return f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="{fill or t["card"]}" stroke="{t["bd"]}"/>'


def tw(s, size):  # largura aproximada de texto sans
    return len(s) * size * 0.56


# ---------------------------------------------------------------- peças
def hero(t):
    w, h = 1200, 300
    rings = "".join(
        f'<circle cx="0" cy="0" r="20" fill="none" stroke="{t["glow"]}" stroke-width="1.5" class="ring" style="animation-delay:{i * 1.2}s"/>'
        for i in range(4))
    ecg = "M0 0 H120 L135 -14 L148 0 H170 L182 -62 L198 48 L212 0 H240 L252 -18 L264 0 H420"
    body = f'''
<defs>
 <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t["hero1"]}"/><stop offset="1" stop-color="{t["hero2"]}"/></linearGradient>
 <radialGradient id="gl" cx=".78" cy=".5" r=".35"><stop offset="0" stop-color="{t["glow"]}" stop-opacity=".22"/><stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>
 <linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="{t["ac"]}" stop-opacity="0"/><stop offset=".35" stop-color="{t["ac"]}"/><stop offset="1" stop-color="{t["ac"]}" stop-opacity="0"/></linearGradient>
 <clipPath id="c"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#c)">
 <rect width="{w}" height="{h}" fill="url(#bg)"/><rect width="{w}" height="{h}" fill="url(#gl)"/>
 <g transform="translate(935 150)">{rings}<circle r="7" fill="{t["ac"]}" class="core"/></g>
 <g transform="translate(725 150)"><path d="{ecg}" fill="none" stroke="url(#ln)" stroke-width="2.2" stroke-linejoin="round" class="ecg"/></g>
</g>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="none" stroke="{t["bd"]}"/>
<g class="in"><text x="64" y="112" font-size="15" letter-spacing="3.5" fill="{t["ac"]}" font-weight="600">RESIDENTE EM IA · BRASÍLIA</text></g>
<g class="in" style="animation-delay:.15s"><text x="62" y="178" font-size="60" font-family="{SERIF}" fill="{t["fg"]}">Pedro Alvim</text></g>
<g class="in" style="animation-delay:.3s"><text x="64" y="220" font-size="18" fill="{t["mu"]}">Python · Machine Learning · Desenvolvimento de Software</text></g>'''
    style = (".ring{transform-box:fill-box;transform-origin:center;animation:ring 4.8s ease-out infinite;opacity:0}"
             "@keyframes ring{0%{transform:scale(.4);opacity:.7}100%{transform:scale(5.5);opacity:0}}"
             ".core{animation:core 1.2s ease-in-out infinite}@keyframes core{50%{opacity:.45}}"
             ".ecg{stroke-dasharray:640;stroke-dashoffset:640;animation:ecg 3.6s linear infinite}"
             "@keyframes ecg{0%{stroke-dashoffset:640}60%{stroke-dashoffset:0}100%{stroke-dashoffset:-640}}")
    return svg(w, h, body, style)


def pill(t, label, primary):
    w, h = int(tw(label, 16) + 48), 44
    fill, stroke, col = (t["ac"], t["ac"], t["acfg"]) if primary else (t["card"], t["bd"], t["fg"])
    body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="21" fill="{fill}" stroke="{stroke}"/>'
            f'<text x="{w / 2}" y="28" font-size="16" font-weight="600" fill="{col}" text-anchor="middle">{e(label)}</text>')
    return svg(w, h, body)


def kpi(t, eyebrow, value, label, sub, i):
    w, h = 290, 128
    body = (box(w, h, t) +
            f'<g class="in" style="animation-delay:{i * .1:.1f}s">'
            f'<text x="20" y="30" font-size="11" letter-spacing="1.8" fill="{t["mu"]}" font-weight="600">{e(eyebrow)}</text>'
            f'<text x="20" y="72" font-size="34" font-family="{SERIF}" fill="{t["ac"]}">{e(value)}</text>'
            f'<text x="20" y="96" font-size="13.5" font-weight="600" fill="{t["fg"]}">{e(label)}</text>'
            f'<text x="20" y="114" font-size="12.5" fill="{t["mu"]}">{e(sub)}</text></g>')
    return svg(w, h, body)


def about(t):
    w, h = 1200, 96
    body = box(w, h, t) + "".join(
        f'<text x="{w / 2}" y="{42 + i * 26}" font-size="17" fill="{t["fg"]}" text-anchor="middle">{e(l)}</text>'
        for i, l in enumerate(ABOUT))
    return svg(w, h, body)


def heading(t, title):
    w, h = 1200, 58
    body = (f'<text x="16" y="36" font-size="28" font-family="{SERIF}" fill="{t["fg"]}">{e(title)}</text>'
            f'<rect x="17" y="47" width="34" height="3" rx="1.5" fill="{t["ac"]}" class="ul"/>')
    return svg(w, h, body, ".ul{transform-box:fill-box;transform-origin:left;animation:ul .8s .2s ease-out backwards}"
                           "@keyframes ul{from{transform:scaleX(0)}}")


def project(t, eyebrow, title, desc, hl, tech):
    w, h = 590, 214
    badge = "Repositório ↗"
    bw = tw(badge, 12.5) + 26
    body = (box(w, h, t) +
            f'<text x="24" y="38" font-size="11.5" letter-spacing="1.8" fill="{t["mu"]}" font-weight="600">{e(eyebrow)}</text>'
            f'<rect x="{w - 24 - bw:.0f}" y="20" width="{bw:.0f}" height="26" rx="13" fill="none" stroke="{t["ac"]}"/>'
            f'<text x="{w - 24 - bw / 2:.0f}" y="37.5" font-size="12.5" fill="{t["ac"]}" text-anchor="middle">{badge}</text>'
            f'<text x="24" y="80" font-size="27" font-family="{SERIF}" fill="{t["fg"]}">{e(title)}</text>' +
            "".join(f'<text x="24" y="{112 + i * 21}" font-size="15" fill="{t["mu"]}">{e(l)}</text>' for i, l in enumerate(desc)) +
            f'<text x="24" y="172" font-size="14.5" font-weight="600" fill="{t["ac"]}">{e(hl)}</text>'
            f'<text x="24" y="196" font-size="13.5" fill="{t["mu"]}">{e(tech)}</text>')
    return svg(w, h, body)


def education(t):
    w = 1200
    h = 40 + len(EDU) * 76
    rows = [box(w, h, t), f'<line x1="44" y1="46" x2="44" y2="{h - 54}" stroke="{t["bd"]}" stroke-width="2"/>']
    for i, (title, org, desc, when) in enumerate(EDU):
        y = 46 + i * 76
        rows.append(f'<g class="in" style="animation-delay:{i * .15:.2f}s">'
                    f'<circle cx="44" cy="{y}" r="7" fill="{t["ac"]}" class="{"live" if when == "atual" else ""}"/>'
                    f'<circle cx="44" cy="{y}" r="3" fill="{t["card"]}"/>'
                    f'<text x="70" y="{y + 6}" font-size="20" font-family="{SERIF}" fill="{t["fg"]}">{e(title)}</text>'
                    f'<text x="70" y="{y + 27}" font-size="13.5" font-weight="600" fill="{t["ac"]}">{e(org)}</text>'
                    f'<text x="70" y="{y + 47}" font-size="13.5" fill="{t["mu"]}">{e(desc)}</text>'
                    f'<text x="{w - 28}" y="{y + 6}" font-size="13" fill="{t["mu"]}" text-anchor="end">{e(when)}</text></g>')
    return svg(w, h, "".join(rows), ".live{animation:live 1.6s ease-in-out infinite}@keyframes live{50%{opacity:.4}}")


def stack(t):
    w = 1200
    h = 30 + len(STACK) * 40
    rows = [box(w, h, t)]
    for i, (k, v) in enumerate(STACK):
        y = 42 + i * 40
        rows.append(f'<text x="28" y="{y}" font-size="11.5" letter-spacing="1.8" font-weight="600" fill="{t["mu"]}">{e(k)}</text>'
                    f'<text x="210" y="{y + 1}" font-size="16" fill="{t["fg"]}">{e(v)}</text>')
    return svg(w, h, "".join(rows))


def activity(t, total, weeks, starts):
    # Cartão no mesmo formato dos cards do Readme Card Studio (840 px, cantos 12, mesmas cores).
    w, pad = 840, 24
    card = "#161b22" if t is THEMES["dark"] else "#f6f8fa"
    inner = w - 2 * pad
    step = inner / max(len(weeks), 1)
    cell = step - 3
    y0 = 92
    peak = max([c for wk in weeks for c in wk] or [0]) or 1
    p = [f'<rect x=".5" y=".5" width="{w - 1}" height="HH" rx="12" fill="{card}" stroke="{t["bd"]}"/>',
         f'<text x="{pad}" y="46" font-size="22" font-family="{SERIF}" fill="{t["fg"]}">Atividade</text>',
         f'<rect x="{pad}" y="58" width="28" height="2" rx="1" fill="{t["ac"]}"/>']
    last = None
    for i, d in enumerate(starts):
        m = int(d[5:7])
        if m != last and i < len(starts) - 2:
            p.append(f'<text x="{pad + i * step:.1f}" y="{y0 - 8}" font-size="10" fill="{t["mu"]}">{MESES[m - 1]}</text>')
        last = m
    for i, wk in enumerate(weeks):
        for j, c in enumerate(wk):
            r = c / peak
            lv = 0 if c == 0 else 1 if r <= .15 else 2 if r <= .35 else 3 if r <= .6 else 4
            fill = t["l"][lv] if lv else t["bd"]
            p.append(f'<rect x="{pad + i * step:.1f}" y="{y0 + j * step:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2" '
                     f'fill="{fill}" class="c" style="animation-delay:{i * .008:.3f}s"/>')
    hy = y0 + 7 * step
    p.append(f'<clipPath id="hm"><rect x="{pad}" y="{y0}" width="{inner}" height="{7 * step:.0f}"/></clipPath>'
             f'<g clip-path="url(#hm)"><rect x="-200" y="{y0}" width="200" height="{7 * step:.0f}" fill="url(#sw)" class="sw"/></g>')
    p.append(f'<text x="{pad}" y="{hy + 26:.0f}" font-size="13" fill="{t["mu"]}">'
             f'<tspan fill="{t["ac"]}" font-weight="600">{total}</tspan> contribuições nos últimos 365 dias</text>')
    h = round(hy + 46)
    p[0] = p[0].replace("HH", str(h - 1))
    defs = (f'<defs><linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="{t["ac"]}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{t["ac"]}" stop-opacity=".25"/><stop offset="1" stop-color="{t["ac"]}" stop-opacity="0"/>'
            f'</linearGradient></defs>')
    return svg(w, h, defs + "".join(p),
               ".c{animation:in .4s ease-out backwards}.sw{animation:sw 6s ease-in-out infinite}"
               "@keyframes sw{0%{transform:translateX(0)}60%,100%{transform:translateX(1000px)}}")


def cta(t):
    w, h = 1200, 150
    body = f'''<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["glow"]}" stop-opacity=".16"/><stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></linearGradient></defs>
{box(w, h, t)}<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="url(#g)"/>
<text x="{w / 2}" y="72" font-size="36" font-family="{SERIF}" fill="{t["fg"]}" text-anchor="middle">Vamos conversar?</text>
<text x="{w / 2}" y="106" font-size="16" fill="{t["mu"]}" text-anchor="middle">Aberto a conversas sobre software, IA e tecnologia para o esporte.</text>'''
    return svg(w, h, body)


# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    total, weeks, starts = fetch_calendar()
    # O resto do README vem do Readme Card Studio (readme-cards.json); aqui só o mapa de contribuições.
    for name, t in THEMES.items():
        write("activity", name, activity(t, total, weeks, starts))
    print(f"ok: {len(os.listdir(OUT))} arquivos, {total} contribuições")


if __name__ == "__main__":
    main()
