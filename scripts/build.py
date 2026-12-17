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
LINKS = [("portfolio", "Portfólio ↗", True), ("linkedin", "LinkedIn", False), ("email", "E-mail", False)]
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
def link_pill(label, primary):
    bg = "linear-gradient(180deg,#b91c1c,#7f1d1d)" if primary else "linear-gradient(180deg,#1f2937,#111827)"
    color = "#FFF7ED" if primary else "var(--gold2)"
    body = (f'<div class="panel" style="background:{bg};border:1.5px solid var(--gold);border-radius:10px"></div>'
            f'<div style="position:absolute;inset:0;display:grid;place-items:center;font-weight:700;font-size:18px;'
            f'letter-spacing:.03em;color:{color}">{e(label)}</div>')
    return page(210, 54, body, ".panel::before{inset:5px;border-radius:6px;border-color:rgba(217,119,6,.4)}")


def ago(iso):
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (datetime.now(timezone.utc) - d).days
    if days <= 0:
        return "hoje"
    if days == 1:
        return "ontem"
    if days < 30:
        return f"{days} dias atrás"
    return f"{d.day} {MESES[d.month - 1].lower()} {d.year}"


REPOS = {"verificaai": "Implementar-pipeline-VerificaAI", "rota": "rota-segura",
         "vigia": "vigia-passagens", "sorteio": "sorteio-fifa-offline"}

ORNAMENT = ('<svg class="orn {cls}" viewBox="0 0 40 40" width="40" height="40"><path d="M2 38V8a6 6 0 0 1 6-6h30" '
            'fill="none" stroke="#D97706" stroke-width="3"/><path d="M8 38V14a6 6 0 0 1 6-6h24" fill="none" stroke="#F59E0B" '
            'stroke-width="1.2" opacity=".8"/><path d="M2 20c6 0 8 4 8 10M20 2c0 6 4 8 10 8" fill="none" stroke="#FCD34D" '
            'stroke-width="1.4"/><circle cx="8" cy="8" r="2.6" fill="#FCD34D"/></svg>')


def ornaments():
    return "".join(ORNAMENT.format(cls=c) for c in ("tl", "tr", "bl", "br"))


def bamboo(side):
    """Silhueta de bambu para as laterais."""
    stalks = []
    for i, (x, w, top) in enumerate(((18, 13, -40), (50, 10, 60), (82, 12, -10), (112, 8, 140))):
        nodes = "".join(f'<rect x="{x - 1}" y="{y}" width="{w + 2}" height="3" rx="1.5"/>' for y in range(top + 70, 900, 92))
        leaves = "".join(
            f'<path d="M{x + w},{y} q36,-14 64,4 q-34,4 -64,-4z"/><path d="M{x},{y + 30} q-30,-12 -54,6 q28,2 54,-6z"/>'
            for y in range(top + 120, 900, 210))
        stalks.append(f'<rect x="{x}" y="{top}" width="{w}" height="1000" rx="4"/>{nodes}{leaves}')
    flip = ' transform="translate(150,0) scale(-1,1)"' if side == "r" else ""
    return (f'<svg class="bamboo {side}" viewBox="0 0 150 900" width="150" height="900" fill="#0b1018">'
            f'<g{flip}>{"".join(stalks)}</g></svg>')


def wave(side):
    """Onda no estilo das gravuras japonesas, para os cantos de baixo."""
    flip = ' transform="translate(260,0) scale(-1,1)"' if side == "r" else ""
    claws = "".join(f'<path d="M{x},{y} q8,-14 20,-6 q-10,0 -12,10" fill="none" stroke="#e5e7eb" stroke-width="2.2" '
                    f'stroke-linecap="round" opacity=".75"/>' for x, y in ((150, 52), (168, 40), (186, 34), (204, 36), (220, 46)))
    return (f'<svg class="wave {side}" viewBox="0 0 260 170" width="340" height="222"><g{flip}>'
            '<path d="M0,170 L0,110 C40,60 90,30 150,40 C200,48 230,80 236,110 C214,86 186,80 166,96 C150,110 156,140 '
            '182,150 C140,156 110,130 112,100 C80,120 70,150 90,170 Z" fill="#2c3d55"/>'
            '<path d="M0,170 L0,128 C34,96 70,82 104,86 C80,104 74,136 96,170 Z" fill="#3d5372"/>'
            '<path d="M0,120 C40,70 92,44 150,50 M10,140 C44,104 80,92 110,96 M24,160 C50,136 76,128 100,130" fill="none" '
            f'stroke="#e2e8f0" stroke-width="1.8" opacity=".75"/>{claws}</g></svg>')


NOISE = ("url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'>"
         "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3'/>"
         "<feColorMatrix values='0 0 0 0 .6  0 0 0 0 .65  0 0 0 0 .75  0 0 0 .09 0'/></filter>"
         "<rect width='300' height='300' filter='url(%23n)'/></svg>\")")

STONE_CSS = f"""
.bg{{position:absolute;inset:0;border-radius:16px;background:{NOISE},radial-gradient(ellipse at 50% 35%,#222c3b,#121925 60%,#0b1018);
border:1px solid #2a3240;overflow:hidden}}
.bamboo{{position:absolute;top:-20px;opacity:.85}}.bamboo.l{{left:-10px}}.bamboo.r{{right:-10px}}
.wave{{position:absolute;bottom:0}}.wave.l{{left:0}}.wave.r{{right:0}}
#gl{{position:absolute;inset:0;z-index:1;pointer-events:none}}
h2{{display:flex;align-items:center;gap:16px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#f3e2bd;white-space:nowrap}}
h2 i{{flex:1;height:1px;background:linear-gradient(90deg,transparent,#b7791f)}}h2 i:last-child{{background:linear-gradient(270deg,transparent,#b7791f)}}
"""


def decor_js(w, h, spots, embers, keep_out):
    """Folhas de bordo 3D e brasas douradas com three.js; keep_out = (x0, x1) onde as brasas ficam raras."""
    return (THREE + '<script type="module">import * as THREE from "three";' + LEAF_SHAPE_JS + f"""
const W={w},H={h},cv=document.getElementById('gl');cv.style.width=W+'px';cv.style.height=H+'px';
const r=new THREE.WebGLRenderer({{canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true}});
r.setPixelRatio(devicePixelRatio);r.setSize(W,H,false);
const sc=new THREE.Scene(),cam=new THREE.OrthographicCamera(0,W,0,-H,-500,500);
sc.add(new THREE.AmbientLight(0xffe4c4,1.1));const d=new THREE.DirectionalLight(0xffb066,2.4);d.position.set(200,300,400);sc.add(d);
const g=new THREE.ExtrudeGeometry(leafShape(THREE),{{depth:.08,bevelEnabled:true,bevelSize:.03,bevelThickness:.03,bevelSegments:1}});
const rnd=rand({w + h}),LC=[0xdc2626,0xb91c1c,0xea580c,0xc2410c];
{json.dumps(spots)}.forEach(([x,y,s],i)=>{{const lf=new THREE.Mesh(g,new THREE.MeshStandardMaterial({{color:LC[i%4],side:THREE.DoubleSide,roughness:.55}}));
  lf.position.set(x,-y,0);lf.rotation.set(rnd()*1.2-.6,rnd()*1.2-.6,rnd()*6.3);lf.scale.set(s,s,s);sc.add(lf);}});
const N={embers},pos=new Float32Array(N*3);
for(let i=0;i<N;i++){{let x=rnd()*W;if(x>{keep_out[0]}&&x<{keep_out[1]}&&rnd()<.8)x=rnd()<.5?rnd()*{keep_out[0]}:{keep_out[1]}+rnd()*(W-{keep_out[1]});
  pos.set([x,-(rnd()*H),10],i*3);}}
const pg=new THREE.BufferGeometry();pg.setAttribute('position',new THREE.BufferAttribute(pos,3));
const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d');const gr=x.createRadialGradient(32,32,0,32,32,32);
gr.addColorStop(0,'rgba(255,214,120,1)');gr.addColorStop(.3,'rgba(245,158,11,.8)');gr.addColorStop(1,'rgba(245,158,11,0)');x.fillStyle=gr;x.fillRect(0,0,64,64);
sc.add(new THREE.Points(pg,new THREE.PointsMaterial({{size:9,map:new THREE.CanvasTexture(c),transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}})));
r.render(sc,cam);</script>""")


def projects_header():
    """Abertura: placa dourada com selo e o título "Projetos em destaque"."""
    w, h = 1400, 230
    body = (f'<div class="bg"></div>{bamboo("l")}{bamboo("r")}<canvas id="gl"></canvas>'
            '<div class="plaque"><span class="line l"></span><span class="line r"></span><div class="plate">'
            '<h1>Projetos &amp; atividades <span>•</span> GitHub de Pedro Alvim</h1>'
            '<p>Identidade visual "Vento de Tsushima" • Portfólio, contribuições e métricas</p>'
            '<div class="seal"><b>開</b><b>発</b></div></div></div>'
            '<h2 class="sec"><i></i>Projetos em destaque<i></i></h2>'
            + decor_js(w, h, [[170, 165, 34], [1230, 170, 30], [1330, 60, 20], [70, 80, 18]], 40, (140, 1260)))
    css = STONE_CSS + """
.plaque{position:absolute;top:0;left:0;right:0;height:112px;z-index:3}
.plaque .line{position:absolute;top:40px;height:6px;border-top:2px solid #b7791f;border-bottom:1px solid #b7791f;width:330px}
.line.l{left:0}.line.r{right:0}
.plate{position:absolute;left:300px;right:300px;top:-2px;height:104px;background:linear-gradient(180deg,#0f1622,#1a2332);
clip-path:polygon(0 0,100% 0,94% 100%,6% 100%);display:flex;flex-direction:column;align-items:center;justify-content:center}
.plate::before{content:"";position:absolute;inset:0;background:linear-gradient(#D97706,#8a5a10);clip-path:polygon(0 0,100% 0,94% 100%,6% 100%,6.4% 96%,93.6% 96%,99.4% 2%,.6% 2%)}
.plate h1{font-size:21px;font-weight:800;letter-spacing:.02em;text-transform:uppercase;color:#f3e2bd;text-shadow:0 2px 0 #000}
.plate h1 span{color:var(--gold)}
.plate p{margin-top:6px;font-size:15px;color:#cbd5e1}
.seal{position:absolute;right:48px;top:24px;width:46px;height:52px;border:2px solid #dc2626;border-radius:4px;display:flex;flex-direction:column;
align-items:center;justify-content:center;font-family:'Shippori Mincho',serif;color:#dc2626;font-size:17px;line-height:1;background:rgba(220,38,38,.08)}
.sec{position:absolute;left:150px;right:150px;top:150px;font-size:26px;z-index:2}
"""
    return page(w, h, body, css)


def project_card(slug, ic, title, desc, tags, badge, repo):
    """Um card clicável, no mesmo fundo de pedra e moldura dourada do painel."""
    w, h = 600, 318
    stars = repo.get("stargazers_count", 0)
    pushed = ago(repo["pushed_at"]) if repo.get("pushed_at") else ""
    tag_html = "".join(f'<span class="tag">{f"<i class=dot style=background:var(--{d}2)></i>" if d else ""}{e(t)}</span>'
                       for t, d in tags)
    tag_html += f'<span class="badge">{icon(badge[0], 19)}{e(badge[1])}</span>'
    meta = f'{icon("clock", 18)}<span>atualizado {e(pushed)}</span>' if pushed else ""
    if stars:
        meta += f'<span class="sep">•</span>★ {stars}'
    body = (f'<div class="bg"></div><div class="frame"></div>'
            f'<article class="card">{ornaments()}<header>{icon(ic, 38)}<h3>{e(title)}</h3></header>'
            f'<p>{e(desc)}</p><div class="tags">{tag_html}</div>'
            f'<footer>{meta}<b class="go">Ver repositório ↗</b></footer></article>')
    css = STONE_CSS + f"""
.frame{{position:absolute;inset:14px;border:2px solid #b7791f;border-radius:6px;box-shadow:inset 0 0 0 5px #131a26,inset 0 0 0 6px #8a5a10}}
.card{{position:absolute;inset:30px;padding:30px 30px 20px;border-radius:8px;background-color:#1b2433;background-image:{SEIGAIHA};
box-shadow:inset 0 0 50px rgba(0,0,0,.55),0 8px 18px rgba(0,0,0,.45);border:1px solid #3b4658;display:flex;flex-direction:column}}
.orn{{position:absolute;width:48px;height:48px}}.orn.tl{{top:-4px;left:-4px}}.orn.tr{{top:-4px;right:-4px;transform:scaleX(-1)}}
.orn.bl{{bottom:-4px;left:-4px;transform:scaleY(-1)}}.orn.br{{bottom:-4px;right:-4px;transform:scale(-1,-1)}}
.card header{{display:flex;align-items:center;gap:12px}}
.card h3{{font-size:30px;font-weight:700;color:#f3e2bd;white-space:nowrap}}
.card .icon{{color:#e2b866}}
.card p{{margin-top:12px;font-size:19.5px;line-height:1.45;color:#e5e7eb}}
.tags{{margin-top:auto;padding-top:14px;display:flex;gap:8px}}
.tag{{display:inline-flex;align-items:center;gap:7px;padding:6px 13px;border-radius:999px;border:1px solid #4b5563;background:rgba(17,24,39,.8);
font-size:16px;white-space:nowrap}}
.dot{{width:10px;height:10px;border-radius:50%}}
.badge{{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border-radius:8px;border:1.5px solid #b7791f;white-space:nowrap;
background:linear-gradient(180deg,#3b2a14,#241c10);color:var(--gold3);font-size:16px;font-weight:700}}
.badge .icon{{color:var(--gold3)}}
.card footer{{margin-top:14px;padding-top:12px;border-top:1px solid #3b4658;display:flex;align-items:center;gap:7px;font-size:15.5px;color:#cbd5e1}}
.card footer .icon{{color:#e2b866}}.sep{{color:#6b7280;margin:0 4px}}
.go{{margin-left:auto;color:#F59E0B;font-weight:600}}
"""
    return page(w, h, body, css)


def activity_block(total, weeks, langs, recent):
    """Atividade & contribuições: gráfico, linguagens e commits recentes."""
    w, h = 1400, 760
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
    colors = ["#65A30D", "#F59E0B", "#DC2626", "#60A5FA"]
    bars = "".join(
        f'<div class="lang"><div class="lt"><span>{e(n)}</span><b style="color:{colors[i]}">{f * 100:.0f}%</b></div>'
        f'<div class="track"><i style="width:{max(3, f / langs[0][1] * 100):.1f}%;background:linear-gradient(90deg,{colors[i]}99,{colors[i]})"></i></div></div>'
        for i, (n, f) in enumerate(langs[:4]))
    items = "".join(f'<li>{icon("commit", 20)}<div><p>Commit em <b>{e(repo)}</b> — {e(msg)}</p><span>{ago(date)}</span></div></li>'
                    for date, repo, msg in recent)
    body = (f'<div class="bg"></div>{bamboo("l")}{bamboo("r")}{wave("l")}{wave("r")}<canvas id="gl"></canvas>'
            f'<main><h2><i></i>Atividade &amp; contribuições<i></i></h2>'
            f'<div class="box contrib"><h4>Contribuições no GitHub</h4><p class="sub">{total} contribuições públicas no último ano</p>'
            f'<div class="cal"><div class="days"><span style="grid-row:1">Dom</span><span style="grid-row:3">Ter</span>'
            f'<span style="grid-row:5">Qui</span><span style="grid-row:7">Sáb</span></div>'
            f'<div><div class="months">{"".join(months)}</div><div class="hm">{"".join(cells)}</div></div></div>'
            f'<div class="legend">Menos {legend} Mais</div></div>'
            f'<div class="box act"><h4>Atividade recente &amp; linguagens</h4><div class="cols">'
            f'<div class="sub-box"><h5>Principais linguagens</h5>{bars}</div>'
            f'<div class="sub-box"><h5>Atividade recente</h5><ul>{items}</ul></div></div></div></main>'
            + decor_js(w, h, [[150, 50, 30], [1250, 55, 34], [1345, 420, 22], [55, 360, 20], [1290, 690, 16]], 60, (150, 1250)))
    css = STONE_CSS + """
main{position:absolute;inset:34px 150px 40px;z-index:2}
h2{font-size:26px;margin-bottom:22px}
.box{position:relative;border:1.5px solid #3b4658;border-radius:10px;background:rgba(17,24,37,.9);padding:22px 28px;box-shadow:0 8px 20px rgba(0,0,0,.35)}
.box h4{font-size:21px;font-weight:800;letter-spacing:.03em;text-transform:uppercase;color:#f3e2bd}
.box .sub{margin-top:4px;font-size:15px;color:#9ca3af}
.contrib{height:270px}
.cal{margin-top:14px;display:grid;grid-template-columns:40px 1fr}
.days{display:grid;grid-template-rows:repeat(7,15px);gap:3.5px;margin-top:22px;font-size:12px;color:#9ca3af;line-height:15px}
.months{display:grid;grid-template-columns:repeat(53,1fr);font-size:12.5px;color:#9ca3af;height:22px}.months span{white-space:nowrap}
.hm{display:grid;grid-template-columns:repeat(53,1fr);grid-template-rows:repeat(7,15px);gap:3.5px}
.hm i,.legend i{display:block;border-radius:3px}
.l0{background:#2a3446}.l1{background:#4d7c0f}.l2{background:#84cc16}.l3{background:#F59E0B}.l4{background:#DC2626}
.legend{position:absolute;right:28px;top:26px;display:flex;align-items:center;gap:5px;font-size:13px;color:#9ca3af}.legend i{width:13px;height:13px}
.act{margin-top:20px;height:336px}
.cols{margin-top:14px;display:grid;grid-template-columns:5fr 7fr;gap:16px}
.sub-box{border:1px solid #3b4658;border-radius:8px;background:#151d2a;padding:16px 20px;height:250px;overflow:hidden;min-width:0}
h5{font-size:18px;font-weight:700;color:#e2b866;margin-bottom:4px}
.lang{margin-top:12px}.lt{display:flex;justify-content:space-between;font-size:15px}
.track{margin-top:6px;height:10px;border-radius:5px;background:#2a3446;overflow:hidden}.track i{display:block;height:100%;border-radius:5px}
ul{list-style:none;position:relative}
ul::before{content:"";position:absolute;left:9px;top:14px;bottom:26px;width:1.5px;background:#4b5563}
li{display:flex;gap:10px;margin-top:11px;position:relative;min-width:0}li>div{min-width:0}
li .icon{color:#e2b866;background:#151d2a;margin-top:1px}
li p{font-size:15px;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
li b{color:#fff;font-weight:600}li span{font-size:13px;color:#9ca3af}
"""
    return page(w, h, body, css)


def footer():
    banner = (OUT / "banner.jpg").as_uri()
    leaves = "".join(leaf(s, f"left:{x}px;top:{y}px;transform:rotate({r}deg);opacity:{o}", c) for x, y, s, r, o, c in (
        (60, 30, 30, -20, .9, "#dc2626"), (130, 120, 22, 40, .7, "#ea580c"), (1100, 36, 32, 25, .9, "#dc2626"),
        (1040, 124, 20, -35, .7, "#b91c1c"), (990, 24, 18, 60, .6, "#f59e0b")))
    body = (f'<div class="panel"><div class="bg"></div></div>{CORNERS}<canvas id="gl"></canvas>{leaves}<div class="in">'
            f'<h3>Vamos conversar?</h3><p>Aberto a conversas sobre IA, software e tecnologia para a saúde.</p></div>{THREE}'
            f'<script type="module">import * as THREE from "three";{LEAF_SHAPE_JS}'
            """
const W=1200,H=190,cv=document.getElementById('gl');
const r=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true});
r.setPixelRatio(devicePixelRatio);r.setSize(W,H,false);
const sc=new THREE.Scene(),cam=new THREE.PerspectiveCamera(35,W/H,.1,100);cam.position.set(0,0,14);
sc.add(new THREE.AmbientLight(0xffe4c4,.9));const d=new THREE.DirectionalLight(0xffb066,2.6);d.position.set(4,6,8);sc.add(d);
const g=new THREE.ExtrudeGeometry(leafShape(THREE),{depth:.05,bevelEnabled:true,bevelSize:.02,bevelThickness:.02,bevelSegments:1});
const rnd=rand(5),LC=[0xdc2626,0xb91c1c,0xea580c,0xf59e0b,0x991b1b];
for(let i=0;i<26;i++){let x=(rnd()<.5?-1:1)*(12+rnd()*15);
  const lf=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:LC[i%5],side:THREE.DoubleSide,roughness:.55}));
  lf.position.set(x,-2.4+rnd()*4.8,-6+rnd()*8);lf.rotation.set(rnd()*6.3,rnd()*6.3,rnd()*6.3);
  const k=.45+rnd()*.6;lf.scale.set(k,k,k);sc.add(lf);}
r.render(sc,cam);
</script>""")
    css = f"""
.bg{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(17,24,39,.95),rgba(17,24,39,.5) 50%,rgba(17,24,39,.95)),
url('{banner}') center 64%/cover}}
#gl{{position:absolute;inset:0;width:1200px;height:190px;z-index:1;border-radius:14px}}
.in{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;z-index:2}}
h3{{font-family:'Kaushan Script',cursive;font-size:54px;font-weight:400;color:#fff;text-shadow:0 3px 12px rgba(0,0,0,.8)}}
p{{font-size:17px;color:#e5e7eb;text-shadow:0 2px 6px #000}}
"""
    return page(1200, 190, body, css)


# ---------------------------------------------------------------- banner animado
def banner_svg():
    """Envolve assets/banner.jpg num SVG com pétalas e folhas caindo e o mar ondulando (CSS + SMIL)."""
    import base64
    import random
    w, h = 2000, 857
    href = "data:image/jpeg;base64," + base64.b64encode((OUT / "banner.jpg").read_bytes()).decode()
    rnd = random.Random(42)
    petal = '<path d="M0,-9 C5,-7 6,1 0,9 C-6,1 -5,-7 0,-9 Z"/>'
    maple = ('<path d="M0,-10 L2,-4 L7,-7 L5,-1 L10,0 L5,2 L7,7 L2,4 L1,10 L0,6 L-1,10 L-2,4 L-7,7 L-5,2 '
             'L-10,0 L-5,-1 L-7,-7 L-2,-4 Z"/>')
    falls = []
    for i in range(46):
        sakura = i % 3 != 0
        x = rnd.randint(300, 2300)
        dur = rnd.uniform(9, 17)
        delay = -rnd.uniform(0, dur)
        size = rnd.uniform(.9, 1.7) if sakura else rnd.uniform(1.1, 2.0)
        if sakura:
            color = rnd.choice(("#fbcfe8", "#f9a8d4", "#fce7f3", "#f472b6"))
        else:
            color = rnd.choice(("#dc2626", "#b91c1c", "#ea580c", "#f59e0b"))
        drift = rnd.randint(380, 760)
        spin = rnd.choice((1, -1)) * rnd.randint(360, 900)
        flip = rnd.uniform(1.6, 3.2)
        shape = petal if sakura else maple
        falls.append(
            f'<g transform="translate({x},-30)"><g style="--dx:-{drift}px;--r:{spin}deg;'
            f'animation:fall {dur:.1f}s linear {delay:.1f}s infinite"><g style="animation:flip {flip:.1f}s ease-in-out '
            f'{delay:.1f}s infinite alternate" fill="{color}" opacity="{rnd.uniform(.75, .95):.2f}" '
            f'transform="scale({size:.2f})">{shape}</g></g></g>')
    glints = "".join(
        f'<ellipse cx="{rnd.randint(880, 1460)}" cy="{y}" rx="{rnd.randint(18, 60)}" ry="1.6" fill="#fff" '
        f'style="animation:glint {rnd.uniform(3, 6):.1f}s ease-in-out {-rnd.uniform(0, 6):.1f}s infinite"/>'
        for y in range(600, 820, 9))
    css = ("@keyframes fall{from{transform:translate(0,0) rotate(0)}to{transform:translate(var(--dx),920px) rotate(var(--r))}}"
           "@keyframes flip{from{transform:scaleX(1)}to{transform:scaleX(-.2)}}"
           "@keyframes glint{0%,100%{opacity:0;transform:translateX(0)}50%{opacity:.45;transform:translateX(-24px)}}"
           "@keyframes rays{0%,100%{opacity:0}50%{opacity:.2}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}"><style>{css}</style><defs>'
        '<filter id="sea" x="820" y="560" width="720" height="300" filterUnits="userSpaceOnUse">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.006 0.045" numOctaves="2" seed="3" result="n">'
        '<animate attributeName="baseFrequency" dur="8s" values="0.006 0.045;0.008 0.065;0.006 0.045" repeatCount="indefinite"/>'
        '</feTurbulence>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="9" xChannelSelector="R" yChannelSelector="G">'
        '<animate attributeName="scale" dur="5s" values="6;11;6" repeatCount="indefinite"/></feDisplacementMap></filter>'
        '<linearGradient id="fx" x1="0" x2="1"><stop offset="0" stop-color="#000"/><stop offset=".14" stop-color="#fff"/>'
        '<stop offset=".86" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
        '<radialGradient id="fr" cx=".5" cy=".45" r=".6"><stop offset=".6" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>'
        f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
        '<rect x="840" y="575" width="680" height="275" fill="url(#fr)"/></mask>'
        f'<mask id="mg" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
        '<rect x="860" y="590" width="640" height="240" fill="url(#fx)"/></mask>'
        '<radialGradient id="ray" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fde68a"/>'
        '<stop offset="1" stop-color="#fde68a" stop-opacity="0"/></radialGradient>'
        f'<image id="bg" href="{href}" xlink:href="{href}" width="{w}" height="{h}"/></defs>'
        '<use href="#bg" xlink:href="#bg"/>'
        '<g mask="url(#m)"><use href="#bg" xlink:href="#bg" filter="url(#sea)"/></g>'
        f'<g mask="url(#mg)">{glints}</g>'
        '<ellipse cx="1000" cy="420" rx="420" ry="220" fill="url(#ray)" style="animation:rays 7s ease-in-out infinite"/>'
        f'{"".join(falls)}</svg>')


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
    pieces = {f"link-{slug}": link_pill(label, primary) for slug, label, primary in LINKS}
    pieces["projetos-abertura"] = projects_header()
    info = {r["name"]: r for r in repos} if langs else {}
    for slug, ic, title, desc, tags, badge in PROJECTS:
        pieces[f"card-{slug}"] = project_card(slug, ic, title, desc, tags, badge, info.get(REPOS[slug], {}))
    if cal and langs:
        pieces["atividade"] = activity_block(*cal, langs, recent or [])
    pieces["rodape"] = footer()
    (OUT / "banner.svg").write_text(banner_svg(), encoding="utf-8")
    print("ok banner.svg")
    with tempfile.TemporaryDirectory() as tmp:
        for name, piece in pieces.items():
            shoot(browser, tmp, name, piece)


if __name__ == "__main__":
    main()
