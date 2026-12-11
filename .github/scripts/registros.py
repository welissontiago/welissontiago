#!/usr/bin/env python3
"""Gera dist/registros.svg: estatísticas do GitHub no estilo souls-like do README.

Roda no workflow com o GITHUB_TOKEN do Actions (só dados públicos).
Uso: python3 registros.py SAIDA.svg [--mock]
"""
import datetime
import html
import json
import os
import sys
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "dist/registros.svg"
MOCK = "--mock" in sys.argv
USER = os.environ.get("USER_LOGIN", "welissontiago")

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
      }
    }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar { totalContributions }
    }
  }
}
"""


def fetch():
    if MOCK:
        return {
            "repositories": {"totalCount": 48, "nodes": [
                {"stargazerCount": 3, "languages": {"edges": [{"size": 90000, "node": {"name": "Java", "color": "#b07219"}}, {"size": 20000, "node": {"name": "HTML", "color": "#e34c26"}}]}},
                {"stargazerCount": 1, "languages": {"edges": [{"size": 60000, "node": {"name": "TypeScript", "color": "#3178c6"}}, {"size": 15000, "node": {"name": "CSS", "color": "#563d7c"}}]}},
                {"stargazerCount": 0, "languages": {"edges": [{"size": 30000, "node": {"name": "JavaScript", "color": "#f1e05a"}}]}},
            ]},
            "pullRequests": {"totalCount": 37}, "issues": {"totalCount": 4},
            "contributionsCollection": {"totalCommitContributions": 412, "contributionCalendar": {"totalContributions": 530}},
        }
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data or not data.get("data", {}).get("user"):
        raise SystemExit(f"erro da API: {data.get('errors')}")
    return data["data"]["user"]


def num(n):
    return f"{n:,}".replace(",", ".")


def build(u):
    repos = u["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, [0, e["node"]["color"] or "#8a8275"])
            langs[n][0] += e["size"]
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:5]
    total = sum(v[0] for _, v in top) or 1

    W, H, P = 836, 262, 32
    serif = "'Cormorant Garamond','EB Garamond',Garamond,Georgia,'Times New Roman',serif"
    BG, LINE, GOLD, GOLDD, BONE, MUTED, FAINT = "#0c0b0a", "#2b2722", "#b39a62", "#7d6b45", "#d9d0c0", "#8a8275", "#5c564d"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Registros do GitHub">',
         "<style>"
         f".l{{font:16px {serif};fill:{MUTED}}}"
         f".v{{font:600 19px {serif};fill:{BONE}}}"
         f".k{{font:600 12px {serif};fill:{GOLDD};letter-spacing:.36em}}"
         f".c{{font:italic 14px {serif};fill:{FAINT}}}"
         f".g{{font:15px {serif};fill:{MUTED}}}"
         f".m{{paint-order:stroke;stroke:{BG};stroke-width:10px;stroke-linejoin:round}}"
         "</style>",
         f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="{BG}" stroke="{LINE}"/>']
    # cantos
    for x, y, d in ((0, 0, "M.5 16V.5H16"), (W - 16, 0, "M0 .5H15.5V16"), (0, H - 16, "M.5 0V15.5H16"), (W - 16, H - 16, "M15.5 0V15.5H0")):
        o.append(f'<g transform="translate({x} {y})"><path d="{d}" fill="none" stroke="{GOLDD}"/></g>')
    rows = [
        [("Contribuições (12 meses)", u["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
         ("Commits (12 meses)", u["contributionsCollection"]["totalCommitContributions"]),
         ("Pull requests", u["pullRequests"]["totalCount"])],
        [("Repositórios públicos", u["repositories"]["totalCount"]),
         ("Estrelas recebidas", stars),
         ("Issues criadas", u["issues"]["totalCount"])],
    ]
    colw = (W - 2 * P - 48) / 2
    for ci, col in enumerate(rows):
        x0 = P + ci * (colw + 48)
        for ri, (lab, val) in enumerate(col):
            y = 50 + ri * 32
            o.append(f'<line x1="{x0}" y1="{y - 4}" x2="{x0 + colw}" y2="{y - 4}" stroke="#3a342c" stroke-dasharray="1 3"/>')
            o.append(f'<text class="l m" x="{x0}" y="{y}">{html.escape(lab)}</text>')
            o.append(f'<text class="v m" x="{x0 + colw}" y="{y}" text-anchor="end">{num(val)}</text>')
    o.append(f'<text class="k" x="{P}" y="160">LÍNGUAS DOMINADAS</text>')
    x, bw = P, W - 2 * P
    for i, (n, (sz, col)) in enumerate(top):
        w = bw * sz / total - (2 if i < len(top) - 1 else 0)
        o.append(f'<rect x="{x:.1f}" y="174" width="{max(w, 1):.1f}" height="4" fill="{col}" fill-opacity=".8"/>')
        x += w + 2
    lx = P
    for n, (sz, col) in top:
        label = f"{n}  {100 * sz / total:.0f}%"
        o.append(f'<rect x="{lx + 1}" y="196" width="6" height="6" fill="{col}" transform="rotate(45 {lx + 4} 199)"/>')
        o.append(f'<text class="g" x="{lx + 14}" y="204">{html.escape(label)}</text>')
        lx += 14 + len(label) * 7.6 + 26
    hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y")
    o.append(f'<text class="c" x="{P}" y="{H - 22}">Atualizado em {hoje}, direto da API do GitHub.</text>')
    o.append("</svg>")
    return "".join(o)


svg = build(fetch())
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print(f"ok: {OUT} ({len(svg)} bytes)")
