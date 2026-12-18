#!/usr/bin/env python3
"""Gera as peças do README no tema "Vento de Tsushima" como PNG.

Cada peça é uma página HTML/CSS (fontes do Google Fonts, texturas e bordas em CSS) que o Chrome
headless fotografa em 2x. O banner é a arte pronta em assets/banner.jpg e não é gerado aqui.

Uso: GH_TOKEN=... python3 scripts/build.py [usuario]
Só usa a biblioteca padrão do Python, mais um Chrome ou Chromium instalado (CHROME=/caminho escolhe um).
Sem GH_TOKEN, o gráfico de contribuições não é refeito.
"""
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else "PedroAlvimm"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
SCALE = 2
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

# ---------------------------------------------------------------- conteúdo (só dados reais)
LINKS = [("portfolio", "Portfólio"), ("linkedin", "LinkedIn"), ("email", "E-mail")]
PROJECTS = [
    ("verificaai", "code", "VerificaAI",
     "Checa informações em português com coleta, análise por NLP (BERTimbau) e trilha auditável.",
     [("Python", "jade"), ("IA", None)], ("check", "214 testes")),
    ("rota", "map", "Rota Segura",
     "Planeja a viagem Brasília → João Pessoa pela luz do dia: mapa, saídas, almoço, pernoite e alertas.",
     [("TypeScript", "gold"), ("React", None)], ("pin", "2.490 km")),
    ("vigia", "radar", "Vigia de Passagens",
     "Vigia o Google Voos 24h e avisa no Telegram quando aparece passagem abaixo da meta.",
     [("Automação", "jade"), ("Python", None)], ("clock", "24h")),
    ("sorteio", "trophy", "Sorteio FIFA",
     "Sorteia times de futebol equilibrados sem internet, com validações e dados locais.",
     [("JavaScript", "gold"), ("Offline", None)], ("check", "29 testes")),
]
# "Mais projetos": os mesmos cards, dentro do bloco recolhível do README.
MORE_PROJECTS = [
    ("fakenews", "code", "Fake News Pipeline",
     "Treina, avalia e usa modelos que classificam notícias como falsas ou verdadeiras.",
     [("Python", None), ("Machine Learning", None)], ("code", "CLI + Streamlit")),
    ("notas", "map", "Notas de Estudo",
     "Cadernos em HTML com cara de anotação à mão: Git e GitHub, SQL, Transformers e IA.",
     [("HTML", None), ("Estudos", None)], ("pin", "Site no ar")),
    ("ecomarket", "code", "EcoMarket",
     "Cadastro de usuários e CRUD de produtos sustentáveis, trabalho final de POO.",
     [("Java", None), ("POO", None)], ("check", "CRUD")),
    ("batalha", "code", "Batalha Naval",
     "Jogo de terminal para praticar orientação a objetos, com guia de estudo do código.",
     [("Python", None), ("POO", None)], ("code", "Terminal")),
    ("acessibus", "map", "AcessiBus",
     "App de mobilidade urbana com informações de acessibilidade no transporte público.",
     [("Acessibilidade", None), ("Mobilidade", None)], ("pin", "Proposta")),
    ("campus", "radar", "Smart Campus",
     "Proposta de catracas inteligentes com IA para a Universidade Católica.",
     [("IA", None), ("Visão computacional", None)], ("pin", "Proposta")),
    ("academia", "clock", "Horários de Academia",
     "App que ajuda alunos a treinar nos horários mais vazios da academia.",
     [("Saúde", None), ("Dados", None)], ("clock", "Proposta")),
]
SKIP_LANGS = {"Jupyter Notebook"}  # notebooks inflam os bytes e não dizem a linguagem usada


# ---------------------------------------------------------------- dados
def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "readme-build"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "bearer " + os.environ["GH_TOKEN"]
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_calendar():
    token = os.environ.get("GH_TOKEN")
    if not token:
        return None
    q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{'
         'totalContributions weeks{contributionDays{date contributionCount}}}}}}')
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                                 headers={"Authorization": "bearer " + token, "User-Agent": "readme-build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], cal["weeks"]


def own_repos():
    return [r for r in api(f"/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]


def fetch_languages(repos):
    tot = {}
    for r in repos:
        for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
            if k not in SKIP_LANGS:
                tot[k] = tot.get(k, 0) + v
    total = sum(tot.values()) or 1
    return [(k, v / total) for k, v in sorted(tot.items(), key=lambda x: -x[1])[:5]]


def fetch_recent(repos):
    """Último commit (sem merges) de cada repositório público, do mais recente ao mais antigo."""
    out = []
    for r in repos:
        if r["name"] == USER:
            continue  # o repositório do perfil só recebe commits do robô
        try:
            commits = api(f"/repos/{USER}/{r['name']}/commits?per_page=10")
        except Exception:
            continue
        c = next((c for c in commits if len(c.get("parents", [])) < 2), None)
        if c:
            out.append((c["commit"]["author"]["date"], r["name"], c["commit"]["message"].splitlines()[0]))
    out.sort(reverse=True)
    return out[:4]


# ---------------------------------------------------------------- HTML
def e(s):
    return html.escape(str(s))


ICONS = {
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.8 2.8L16.5 9.5"/>',
    "pin": '<path d="M12 21s-6.5-6.1-6.5-11a6.5 6.5 0 0 1 13 0c0 4.9-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2.2"/>',
    "trophy": '<path d="M7 4h10v5a5 5 0 0 1-10 0V4zM7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4M12 14v4M8 21h8M9.5 18h5"/>',
    "code": '<rect x="3.5" y="4" width="17" height="16" rx="2"/><path d="M9.5 9.5L7 12l2.5 2.5M14.5 9.5L17 12l-2.5 2.5"/>',
    "map": '<path d="M3.5 6.5l5-2 7 2.5 5-2v13l-5 2-7-2.5-5 2zM8.5 4.5v13M15.5 7v13"/>',
    "radar": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 12l6.5-6.5"/>',
    "commit": '<circle cx="12" cy="12" r="3.5"/><path d="M3 12h5.5M15.5 12H21"/>',
}


def icon(name, size=24):
    return (f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def leaf(size, style, color="#dc2626"):
    return (f'<svg class="leaf" viewBox="-12 -12 24 28" width="{size}" height="{size}" style="{style}">'
            f'<path fill="{color}" d="M0,-10 L2,-4 L7,-7 L5,-1 L10,0 L5,2 L7,7 L2,4 L1,10 L0,6 L-1,10 L-2,4 L-7,7 L-5,2 '
            f'L-10,0 L-5,-1 L-7,-7 L-2,-4 Z"/><path d="M0,9 L0,15" stroke="{color}" stroke-width="1"/></svg>')


SEIGAIHA = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='48' height='24'>"
            + "".join(f"<path d='M{x - 24},{y} a24,24 0 0 1 48,0 M{x - 17},{y} a17,17 0 0 1 34,0 M{x - 10},{y} a10,10 0 0 1 20,0' "
                      "fill='none' stroke='%23D97706' stroke-opacity='.10' stroke-width='1'/>"
                      for x, y in ((0, 24), (48, 24), (24, 12), (0, 0), (48, 0)))
            + "</svg>\")")

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Shippori+Mincho:wght@600;800&family=Kaushan+Script&display=block');
:root{--navy:#111827;--slate:#374151;--gold:#D97706;--gold2:#F59E0B;--gold3:#FCD34D;
--jade2:#65A30D;--text:#E5E7EB;--muted:#9CA3AF}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:transparent;width:%(w)dpx;height:%(h)dpx;overflow:hidden}
body{font-family:Inter,system-ui,sans-serif;color:var(--text);-webkit-font-smoothing:antialiased;position:relative}
.panel{position:absolute;inset:0;border-radius:14px;background:var(--navy);border:1px solid #2a3240;overflow:hidden}
.panel::before{content:"";position:absolute;inset:8px;border:1px solid rgba(217,119,6,.35);border-radius:9px;z-index:1}
.seigaiha{background-image:%(seig)s}
.c{position:absolute;width:26px;height:26px;border:2.5px solid var(--gold);z-index:3}
.c::after{content:"";position:absolute;width:7px;height:7px;background:var(--gold);transform:rotate(45deg)}
.c.tl{top:8px;left:8px;border-right:0;border-bottom:0}.c.tl::after{top:-5px;left:-5px}
.c.tr{top:8px;right:8px;border-left:0;border-bottom:0}.c.tr::after{top:-5px;right:-5px}
.c.bl{bottom:8px;left:8px;border-right:0;border-top:0}.c.bl::after{bottom:-5px;left:-5px}
.c.br{bottom:8px;right:8px;border-left:0;border-top:0}.c.br::after{bottom:-5px;right:-5px}
.icon{color:var(--gold2);flex:none}
.leaf{position:absolute;z-index:2}
.eyebrow{font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--gold2)}
""".strip()

CORNERS = '<i class="c tl"></i><i class="c tr"></i><i class="c bl"></i><i class="c br"></i>'


def page(w, h, body, extra_css=""):
    css = CSS % {"w": w, "h": h, "seig": SEIGAIHA}
    return w, h, f'<!doctype html><html><head><meta charset="utf-8"><style>{css}{extra_css}</style></head><body>{body}</body></html>'


THREE = ('<script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.170.0/build/three.module.js"}}</script>')

LEAF_SHAPE_JS = """
function leafShape(THREE){
  const p=[[0,-10],[2,-4],[7,-7],[5,-1],[10,0],[5,2],[7,7],[2,4],[1,10],[0,6],[-1,10],[-2,4],[-7,7],[-5,2],[-10,0],[-5,-1],[-7,-7],[-2,-4]];
  const s=new THREE.Shape();p.forEach(([x,y],i)=>i?s.lineTo(x/10,-y/10):s.moveTo(x/10,-y/10));s.closePath();return s;
}
function rand(seed){return()=>{seed=(seed*16807)%2147483647;return(seed-1)/2147483646}}
"""


# ---------------------------------------------------------------- peças
BRAND_ICONS = {
    "portfolio": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3z"/>',
    "linkedin": '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M8 10.5V16M8 7.8v.1M11.5 16v-5.5M11.5 13c0-1.6 1-2.6 2.4-2.6s2.1.9 2.1 2.6V16"/>',
    "email": '<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="M4 7l8 6 8-6"/>',
}


def link_pill(slug, label):
    """Botão discreto: fundo escuro sólido (lê bem no tema claro e no escuro), borda fina e ícone de traço."""
    svg_icon = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
                'stroke-linecap="round" stroke-linejoin="round">' + BRAND_ICONS[slug] + '</svg>')
    body = f'<a class="btn">{svg_icon}<span>{e(label)}</span></a>'
    css = """
.btn{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:10px;border-radius:8px;
background:#0f141c;border:1px solid #2b3340;color:#e6edf3;font-size:15px;font-weight:500;letter-spacing:.01em}
.btn svg{color:#d4a24c}
"""
    return page(176, 44, body, css)


def ago(iso):
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (datetime.now(timezone.utc) - d).days
    if days <= 0:
        return "hoje"
    if days == 1:
        return "ontem"
    if days < 30:
        return f"há {days} dias"
    return f"em {d.day} {MESES[d.month - 1].lower()} {d.year}"


REPOS = {"verificaai": "Implementar-pipeline-VerificaAI", "rota": "rota-segura",
         "vigia": "vigia-passagens", "sorteio": "sorteio-fifa-offline",
         "fakenews": "Fake-news", "notas": "notas-de-estudo", "ecomarket": "Trabalho-POO_FINAL",
         "batalha": "batalha-naval-estudo", "acessibus": "Projeto-AcessiBus",
         "campus": "Projeto-Smart-Campus-Universidade-Cat-lica",
         "academia": "Aplicativo-de-Hor-rios-Inteligentes-para-Academia"}
# categoria (linha de cima do card) e um ideograma discreto de fundo
EXTRA = {"verificaai": ("IA · NLP", "検"), "rota": ("Web · Mapas", "道"),
         "vigia": ("Automação", "見"), "sorteio": ("Web · Offline", "球"),
         "fakenews": ("IA · Dados", "偽"), "notas": ("Estudos", "記"), "ecomarket": ("Software · POO", "環"),
         "batalha": ("Jogo · POO", "海"), "acessibus": ("Mobilidade", "乗"), "campus": ("IA · Campus", "門"),
         "academia": ("Saúde · Dados", "時")}
# o card aponta para o site em vez do repositório
CTA = {"notas": "Ver site"}

# fundo das peças: a própria arte do banner, desfocada e escurecida, com vinheta
BACKDROP_CSS = """
.bg{position:absolute;inset:0;border-radius:14px;overflow:hidden;background:#0b0f16;border:1px solid #1f2632}
.bg::before{content:"";position:absolute;inset:-30px;background:url('%(art)s') %(pos)s/cover;filter:blur(%(blur)dpx) saturate(.75) brightness(.42)}
.bg::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50%% 0%%,rgba(11,15,22,.35),rgba(11,15,22,.92) 75%%),
linear-gradient(180deg,rgba(11,15,22,.2),rgba(11,15,22,.75))}
#gl{position:absolute;inset:0;z-index:1;pointer-events:none}
.kicker{font-size:16px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:#e0b25e}
.rule{height:1px;background:linear-gradient(90deg,rgba(212,162,76,.7),rgba(212,162,76,0))}
"""


def backdrop(pos="center 60%", blur=10):
    return BACKDROP_CSS % {"art": (OUT / "banner.jpg").as_uri(), "pos": pos, "blur": blur}


def decor_js(w, h, spots):
    """Poucas folhas de bordo em 3D (three.js), só nas margens."""
    return (THREE + '<script type="module">import * as THREE from "three";' + LEAF_SHAPE_JS + f"""
const W={w},H={h},cv=document.getElementById('gl');cv.style.width=W+'px';cv.style.height=H+'px';
const r=new THREE.WebGLRenderer({{canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true}});
r.setPixelRatio(devicePixelRatio);r.setSize(W,H,false);
const sc=new THREE.Scene(),cam=new THREE.OrthographicCamera(0,W,0,-H,-500,500);
sc.add(new THREE.AmbientLight(0xffe4c4,.9));const d=new THREE.DirectionalLight(0xffb066,2.0);d.position.set(200,300,400);sc.add(d);
const g=new THREE.ExtrudeGeometry(leafShape(THREE),{{depth:.06,bevelEnabled:true,bevelSize:.02,bevelThickness:.02,bevelSegments:1}});
const rnd=rand({w + h}),LC=[0xb91c1c,0x9a3412,0xc2410c];
{json.dumps(spots)}.forEach(([x,y,s],i)=>{{const m=new THREE.MeshStandardMaterial({{color:LC[i%3],side:THREE.DoubleSide,roughness:.6,transparent:true,opacity:.85}});
  const lf=new THREE.Mesh(g,m);lf.position.set(x,-y,0);lf.rotation.set(rnd()*1.4-.7,rnd()*1.4-.7,rnd()*6.3);lf.scale.set(s,s,s);sc.add(lf);}});
r.render(sc,cam);</script>""")


def intro(mobile=False):
    """Apresentação logo abaixo do banner: vidro fosco claro sobre a arte, para não ficar tudo escuro.
    No celular, cada título vai numa linha, com letras maiores."""
    # 160 px no mínimo: o Chrome headless corta capturas de janelas mais baixas.
    w, h = (800, 380) if mobile else (1400, 160)
    sep = '<br>' if mobile else '<i>·</i>'
    body = ('<div class="art"></div><div class="glass"><p class="role">Residente em Inteligência Artificial'
            f'{sep}Pós-graduando em Ciência de Dados e IA{sep}Estudante de ADS</p>'
            '<p class="stack">Python <b>•</b> Machine Learning ' + ('<br>' if mobile else '<b>•</b> ')
            + 'Desenvolvimento de Software</p></div>')
    css = """
.art{position:absolute;inset:0;border-radius:14px;overflow:hidden;background:#1a2230}
.art::before{content:"";position:absolute;inset:-40px;background:url('%(art)s') center 38%%/cover;
filter:blur(18px) saturate(.9) brightness(.7)}
.glass{position:absolute;inset:0;border-radius:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;
background:radial-gradient(ellipse 60%% 90%% at 50%% 50%%,rgba(15,20,28,.28),rgba(15,20,28,0)),linear-gradient(180deg,rgba(255,255,255,.14),rgba(255,255,255,.06));border:1px solid rgba(255,255,255,.22);
box-shadow:inset 0 1px 0 rgba(255,255,255,.25);backdrop-filter:blur(6px)}
.role{font-size:24px;font-weight:600;color:#f8fafc;letter-spacing:.005em;text-shadow:0 1px 10px rgba(0,0,0,.45)}
.role i{font-style:normal;color:#fcd9a0;margin:0 14px}
.stack{font-size:19px;font-weight:500;color:#e5e9ef;letter-spacing:.04em;text-shadow:0 1px 8px rgba(0,0,0,.45)}
.stack b{color:#d4a24c;font-weight:700;margin:0 8px}
""" % {"art": (OUT / "banner.jpg").as_uri()}
    if mobile:
        css += """
.glass{gap:26px;padding:0 32px;text-align:center}
.role{font-size:33px;line-height:1.5;white-space:nowrap}
.stack{font-size:26px;line-height:1.5;letter-spacing:.02em;white-space:nowrap}
.stack b{margin:0 6px}
"""
    return page(w, h, body, css)


def projects_header(mobile=False):
    """Abertura da seção: título sóbrio sobre a arte desfocada. No celular, letras maiores."""
    w, h = (800, 290) if mobile else (1400, 170)
    leaves = [[700, 40, 16], [750, 120, 11]] if mobile else [[1240, 40, 16], [1300, 112, 11]]
    body = (f'<div class="bg"></div><canvas id="gl"></canvas><div class="in">'
            f'<div><p class="kicker">作品 &nbsp;·&nbsp; Projetos</p><h2>Projetos em destaque</h2>'
            f'<p class="sub">Seleção de trabalhos em inteligência artificial, dados e software.</p></div>'
            f'<div class="seal">開<br>発</div></div><div class="rule line"></div>'
            + decor_js(w, h, leaves))
    css = backdrop("center 30%", 12) + """
.in{position:absolute;inset:0;padding:0 56px;display:flex;align-items:center;justify-content:space-between;z-index:2}
h2{margin-top:8px;font-size:42px;font-weight:700;color:#f8fafc;letter-spacing:-.015em}
.sub{margin-top:8px;font-size:21px;color:#c9d1db}
.seal{width:44px;height:58px;border:1.5px solid #b91c1c;border-radius:3px;color:#dc2626;font-family:'Shippori Mincho',serif;
font-size:17px;line-height:23px;text-align:center;padding-top:5px;margin-right:110px;opacity:.9}
.line{position:absolute;left:56px;right:56px;bottom:0;z-index:2}
"""
    if mobile:
        css += """
.in{padding:0 48px}
.kicker{font-size:22px}
h2{margin-top:12px;font-size:54px}
.sub{margin-top:14px;font-size:29px;line-height:1.4;max-width:600px}
.seal{width:56px;height:74px;font-size:22px;line-height:29px;margin-right:0;align-self:flex-start;margin-top:48px}
.line{left:48px;right:48px}
"""
    return page(w, h, body, css)


# miniatura da tela de cada projeto (assets/thumbs); sem captura, o card mostra o ideograma do projeto
THUMBS = {"verificaai": "verificaai.webp", "sorteio": "sorteio.webp", "notas": "notas.webp", "batalha": "batalha.webp"}
PROPOSALS = {"acessibus", "campus", "academia"}  # ideias ainda sem código: ficam num bloco à parte


def project_card(slug, ic, title, desc, tags, badge, repo, index, mobile=False):
    """Card de projeto em uma linha inteira: texto à esquerda e miniatura à direita.
    mobile=True gera a versão para telas estreitas: miniatura em cima e letras maiores."""
    w, h = (800, 760) if mobile else (1400, 380)
    cat, kanji = EXTRA[slug]
    stars = repo.get("stargazers_count", 0)
    pushed = ago(repo["pushed_at"]) if repo.get("pushed_at") else ""
    chips = "".join(f'<span class="chip">{e(t)}</span>' for t, _ in tags)
    chips += f'<span class="chip metric">{icon(badge[0], 20 if mobile else 17)}{e(badge[1])}</span>'
    meta = f'Atualizado {e(pushed)}' if pushed else ""
    if stars:
        meta += f' &nbsp;·&nbsp; ★ {stars}'
    if slug in THUMBS:
        thumb = f'<div class="thumb"><img src="{(OUT / "thumbs" / THUMBS[slug]).as_uri()}" alt=""></div>'
    else:
        thumb = f'<div class="thumb ph"><span>{kanji}</span></div>'
    body = (f'<div class="bg"></div><article class="card">{thumb}<div class="txt">'
            f'<p class="kicker"><b>{index:02d}</b>&nbsp;&nbsp;{e(cat)}</p>'
            f'<h3>{e(title)}</h3><p class="desc">{e(desc)}</p><div class="chips">{chips}</div>'
            f'<footer><span>{meta}</span><b>{e(CTA.get(slug, "Ver repositório"))} &nbsp;→</b></footer></div></article>')
    css = backdrop(f"{20 + index * 7}% 55%", 14) + """
.card{position:absolute;inset:14px;border-radius:10px;background:rgba(13,18,27,.86);border:1px solid rgba(255,255,255,.07);
box-shadow:0 10px 30px rgba(0,0,0,.35);display:flex;overflow:hidden;z-index:2}
.card::before{content:"";position:absolute;left:36px;top:0;width:64px;height:2px;background:#d4a24c;z-index:3}
.txt{flex:1;min-width:0;display:flex;flex-direction:column;padding:34px 40px 24px}
.kicker b{color:#e5e7eb;font-weight:700}
h3{margin-top:10px;color:#f8fafc;font-weight:700;letter-spacing:-.015em}
.desc{margin-top:10px;line-height:1.45;color:#c9d1db}
.chips{margin-top:auto;display:flex;flex-wrap:wrap;gap:10px}
.chip{display:inline-flex;align-items:center;gap:7px;padding:6px 14px;border-radius:6px;border:1px solid rgba(255,255,255,.14);
font-weight:500;color:#e5e7eb;white-space:nowrap}
.chip.metric{border-color:rgba(212,162,76,.55);color:#e8c07a}.chip.metric .icon{color:#d4a24c}
footer{margin-top:16px;padding-top:14px;border-top:1px solid rgba(255,255,255,.08);display:flex;justify-content:space-between;color:#aab3bf}
footer b{color:#e0b25e;font-weight:700}
.thumb{position:relative;flex:none;overflow:hidden;background:#0b0f16}
.thumb img{width:100%;height:100%;object-fit:cover;object-position:top center;display:block}
.thumb::after{content:"";position:absolute;inset:0;box-shadow:inset 0 0 0 1px rgba(212,162,76,.35)}
.thumb.ph{display:grid;place-items:center;background:radial-gradient(ellipse at 50% 40%,rgba(212,162,76,.16),rgba(11,15,22,.0) 70%),#0f141d}
.thumb.ph span{font-family:'Shippori Mincho',serif;font-weight:800;color:#d4a24c;opacity:.55;line-height:1}
"""
    if mobile:
        css += """
.card{flex-direction:column}
.thumb{height:330px;width:100%}.thumb::after{box-shadow:inset 0 -1px 0 rgba(212,162,76,.45)}
.thumb.ph span{font-size:170px}
.txt{padding:30px 36px 24px}
.kicker{font-size:22px}h3{font-size:50px}.desc{font-size:29px}
.chip{font-size:23px}footer{font-size:23px}
"""
    else:
        css += """
.card{flex-direction:row-reverse}
.thumb{width:540px;height:100%}.thumb::after{box-shadow:inset 1px 0 0 rgba(212,162,76,.45)}
.thumb.ph span{font-size:190px}
.kicker{font-size:18px}h3{font-size:44px}.desc{font-size:25px;max-width:700px}
.chip{font-size:19px}footer{font-size:19px}
"""
    return page(w, h, body, css)


def activity_block(total, weeks, langs, recent):
    """Atividade: gráfico de contribuições, linguagens e commits recentes, em painéis limpos."""
    w, h = 1400, 770
    peak = max([d["contributionCount"] for wk in weeks for d in wk["contributionDays"]] or [0]) or 1
    cells, months, last = [], [], None
    for i, wk in enumerate(weeks):
        m = int(wk["contributionDays"][0]["date"][5:7])
        if m != last and i < len(weeks) - 2:
            months.append(f'<span style="grid-column:{i + 1}">{MESES[m - 1]}</span>')
        last = m
        for d in wk["contributionDays"]:
            c = d["contributionCount"]
            q = c / peak
            lv = 0 if c == 0 else 1 if q <= .15 else 2 if q <= .35 else 3 if q <= .6 else 4
            row = datetime.fromisoformat(d["date"]).isoweekday() % 7 + 1
            cells.append(f'<i class="l{lv}" style="grid-column:{i + 1};grid-row:{row}"></i>')
    legend = "".join(f'<i class="l{k}"></i>' for k in range(5))
    bars = "".join(
        f'<div class="lang"><div class="lt"><span>{e(n)}</span><b>{f * 100:.0f}%</b></div>'
        f'<div class="track"><i style="width:{max(3, f / langs[0][1] * 100):.1f}%;opacity:{1 - i * .18:.2f}"></i></div></div>'
        for i, (n, f) in enumerate(langs[:4]))
    items = "".join(f'<li><i class="pt"></i><div><p><b>{e(repo)}</b> &nbsp;{e(msg)}</p><span>{ago(date).capitalize()}</span></div></li>'
                    for date, repo, msg in recent)
    body = (f'<div class="bg"></div><canvas id="gl"></canvas><main>'
            f'<header><div><p class="kicker">活動 &nbsp;·&nbsp; Atividade</p><h2>Atividade no GitHub</h2></div>'
            f'<div class="total"><b>{total}</b><span>contribuições públicas<br>nos últimos 12 meses</span></div></header>'
            f'<section class="panel cal-p"><div class="cal"><div class="days"><span style="grid-row:2">Seg</span>'
            f'<span style="grid-row:4">Qua</span><span style="grid-row:6">Sex</span></div>'
            f'<div><div class="months">{"".join(months)}</div><div class="hm">{"".join(cells)}</div></div></div>'
            f'<div class="legend">Menos {legend} Mais</div></section>'
            f'<div class="cols"><section class="panel"><h4>Linguagens</h4>{bars}</section>'
            f'<section class="panel"><h4>Commits recentes</h4><ul>{items}</ul></section></div></main>'
            + decor_js(w, h, [[1330, 46, 14], [60, 640, 12]]))
    css = backdrop("center 70%", 12) + """
main{position:absolute;inset:44px 56px 40px;z-index:2}
header{display:flex;justify-content:space-between;align-items:flex-end}
h2{margin-top:8px;font-size:40px;font-weight:700;color:#f8fafc;letter-spacing:-.015em}
.total{display:flex;align-items:center;gap:14px;text-align:left}
.total b{font-size:44px;font-weight:700;color:#e8c07a;letter-spacing:-.02em}
.total span{font-size:17px;line-height:1.35;color:#c9d1db}
.panel::before{display:none}
.panel{position:relative;border-radius:10px;background:rgba(13,18,27,.86);border:1px solid rgba(255,255,255,.07);padding:22px 26px}
.cal-p{margin-top:24px;height:228px}
.cal{display:grid;grid-template-columns:46px 1fr}
.days{display:grid;grid-template-rows:repeat(7,16px);gap:4px;margin-top:24px;font-size:14px;color:#a3adba;line-height:16px}
.months{display:grid;grid-template-columns:repeat(53,1fr);font-size:14.5px;color:#a3adba;height:24px}.months span{white-space:nowrap}
.hm{display:grid;grid-template-columns:repeat(53,1fr);grid-template-rows:repeat(7,16px);gap:4px}
.hm i,.legend i{display:block;border-radius:3px}
.l0{background:#1c2330}.l1{background:#3d3420}.l2{background:#6b5223}.l3{background:#a87a2e}.l4{background:#e8b45a}
.legend{position:absolute;right:26px;bottom:16px;display:flex;align-items:center;gap:5px;font-size:14.5px;color:#a3adba}.legend i{width:12px;height:12px}
.cols{margin-top:18px;display:grid;grid-template-columns:5fr 7fr;gap:18px}
.cols .panel{height:318px;overflow:hidden;min-width:0}
h4{font-size:15.5px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:#d4a24c;margin-bottom:6px}
.lang{margin-top:14px}.lt{display:flex;justify-content:space-between;font-size:17.5px;color:#e5e7eb}.lt b{font-weight:600;color:#e5e7eb}
.track{margin-top:7px;height:6px;border-radius:3px;background:#1c2330;overflow:hidden}.track i{display:block;height:100%;border-radius:3px;background:#d4a24c}
ul{list-style:none;position:relative;margin-top:4px}
ul::before{content:"";position:absolute;left:4px;top:16px;bottom:30px;width:1px;background:#2b3340}
li{display:flex;gap:16px;margin-top:12px;position:relative;min-width:0}li>div{min-width:0}
.pt{flex:none;width:9px;height:9px;margin-top:6px;border-radius:50%;border:1.5px solid #d4a24c;background:#0d121b}
li p{font-size:17px;line-height:1.4;color:#c9d1db;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
li b{color:#f8fafc;font-weight:600}li span{font-size:14.5px;color:#a3adba}
"""
    return page(w, h, body, css)


def footer():
    w, h = 1400, 170
    body = (f'<div class="bg"></div><canvas id="gl"></canvas><div class="in"><p class="kicker">連絡 &nbsp;·&nbsp; Contato</p>'
            f'<h3>Vamos conversar?</h3><p class="sub">Aberto a conversas sobre IA, software e tecnologia para a saúde.</p></div>'
            + decor_js(w, h, [[150, 60, 16], [1250, 110, 14]]))
    css = backdrop("center 62%", 6) + """
.bg::after{background:linear-gradient(90deg,rgba(11,15,22,.92),rgba(11,15,22,.55) 50%,rgba(11,15,22,.92))}
.in{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;z-index:2}
h3{margin-top:10px;font-size:40px;font-weight:700;color:#f8fafc;letter-spacing:-.015em}
.sub{margin-top:8px;font-size:21px;color:#c9d1db}
"""
    return page(w, h, body, css)


# ---------------------------------------------------------------- render
def chrome():
    for c in (os.environ.get("CHROME"), "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if c and (shutil.which(c) or Path(c).exists()):
            return shutil.which(c) or c
    sys.exit("erro: Chrome não encontrado (defina CHROME=/caminho)")


def shoot(browser, tmp, name, piece):
    w, h, doc = piece
    src = Path(tmp) / f"{name}.html"
    src.write_text(doc, encoding="utf-8")
    dst = OUT / f"{name}.png"
    subprocess.run([browser, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars", "--no-sandbox",
                    "--allow-file-access-from-files", f"--force-device-scale-factor={SCALE}",
                    "--default-background-color=00000000", f"--window-size={w},{h}",
                    "--virtual-time-budget=8000", f"--user-data-dir={tmp}/profile-{name}",
                    f"--screenshot={dst}", src.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    print("ok", dst.name)


def main():
    OUT.mkdir(exist_ok=True)
    browser = chrome()
    cal = fetch_calendar()
    try:
        repos = own_repos()
        langs, recent = fetch_languages(repos), fetch_recent(repos)
    except Exception as err:  # sem rede: mantém as peças dinâmicas anteriores
        print("aviso: API indisponível:", err)
        langs = recent = None
        repos = []
    pieces = {f"link-{slug}": link_pill(slug, label) for slug, label in LINKS}
    pieces["apresentacao"] = intro()
    pieces["apresentacao-mobile"] = intro(mobile=True)
    pieces["projetos-abertura"] = projects_header()
    pieces["projetos-abertura-mobile"] = projects_header(mobile=True)
    info = {r["name"]: r for r in repos} if langs else {}
    for i, (slug, ic, title, desc, tags, badge) in enumerate(PROJECTS + MORE_PROJECTS, 1):
        args = (slug, ic, title, desc, tags, badge, info.get(REPOS[slug], {}), i)
        pieces[f"card-{slug}"] = project_card(*args)
        pieces[f"card-{slug}-mobile"] = project_card(*args, mobile=True)
    if cal and langs:
        pieces["atividade"] = activity_block(*cal, langs, recent or [])
    pieces["rodape"] = footer()
    with tempfile.TemporaryDirectory() as tmp:
        for name, piece in pieces.items():
            shoot(browser, tmp, name, piece)


if __name__ == "__main__":
    main()
