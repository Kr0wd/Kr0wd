"""Render the profile SVGs (banner, spec card, project cards; dark and light) and the README foundational table.

Standard library only. Reads live repository metadata from the GitHub API.
Every SVG is animated with SMIL and CSS only, and is parsed as strict XML before it is written.
"""
import json
import math
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import escape

USER = "Kr0wd"
FLAGSHIP = {"Kr0wd", "OpsPilot", "AegisGraph", "ModelProof", "StreamForge"}

LEFT = 360
PREFIX = 17  # "Key" + space + dots + space; every value starts at this column

THEMES = {
    "dark": dict(bg="#0d1117", line="#30363d", fg="#e6edf3", key="#58a6ff", dim="#484f58", mute="#8b949e", ok="#3fb950",
                 g1="#161b22", g2="#21262d"),
    "light": dict(bg="#f6f8fa", line="#d0d7de", fg="#1f2328", key="#0969da", dim="#8c959f", mute="#59636e", ok="#1a7f37",
                  g1="#eaeef2", g2="#d0d7de"),
}

# Facts checked against each repository's contents; GitHub carries no description for most of them.
FOUNDATIONAL = {
    "webguard-extension": "Phishing-detection browser extension: CNN-BiLSTM, SVM and XGBoost ensemble served by Flask.",
    "cartoon-portfolio": "Static HTML, CSS and JavaScript portfolio of graphic design work.",
    "taxule_tax": "Taxule marketing site in Next.js 16, TypeScript and Tailwind.",
    "project-page-template": "Single-file HTML template for project write-ups with a screenshot carousel.",
    "SS": "Two-pass assembler and macro processor in C, with symbol and opcode tables.",
    "algorush": "React and Vite route planner comparing cab, metro and bus options on a map.",
    "labcodes": "Operating-systems lab programs in C: CPU scheduling, paging, banker's algorithm.",
    "Lab-Codes": "Data structures in C (stacks, queues, lists, trees, graphs, sorting) plus Java exercises.",
}

GLYPHS = {
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
}

LOOP = ["INGEST & CORRELATE", "BOUND & VERIFY", "GATE & AUDIT"]

# slug, category, name, two description lines, pipeline nodes (each at most two label lines)
PROJECTS = [
    ("opspilot", "AGENTIC SRE", "OpsPilot",
     ("Root causes must cite evidence; recovery needs", "an approver and runs once, from an allow-list."),
     [("Telemetry",), ("Hypothesis",), ("Citation", "Gate"), ("Allowlisted", "Recovery")]),
    ("aegisgraph", "STATEFUL RAG", "AegisGraph",
     ("Evidence, verdict and narrative stay separate;", "rules, not the LLM, decide the verdict."),
     [("Indicator",), ("SSRF", "Guard"), ("LangGraph", "+ pgvector"), ("Risk", "Score")]),
    ("modelproof", "LLMOPS CI GATE", "ModelProof",
     ("Fails CI when a prompt or model swap regresses", "quality, cost or latency; spend is capped."),
     [("Candidate",), ("6", "Evaluators"), ("Spend", "Cap"), ("Exit", "0/1/2/3")]),
    ("streamforge", "STREAMING ML", "StreamForge",
     ("Bad events go to a dead-letter topic; offsets", "and events commit in one Postgres transaction."),
     [("Kafka",), ("MLflow",), ("Atomic Postgres", "/ events.dlq")]),
]


def fetch_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USER}/repos?per_page=100"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{USER}-profile-build"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------- shared SVG helpers ----------

EASE = "cubic-bezier(.2,0,0,1)"
RM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.pulse,.bar{display:none}}"


def T(x: float, y: float, parts: list[tuple[str, str]], cls: str = "m", size: int = 13, anchor: str = "") -> str:
    """One monospace run; textLength pins every character to 0.6em so columns cannot drift."""
    n = sum(len(t) for _, t in parts)
    spans = "".join(f'<tspan class="{c}">{escape(t)}</tspan>' for c, t in parts)
    a = f' text-anchor="{anchor}"' if anchor else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" xml:space="preserve" class="{cls}"{a} '
            f'textLength="{n * 0.6 * size:.1f}" lengthAdjust="spacing">{spans}</text>')


def css(c: dict) -> list[str]:
    return [
        ".m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace}",
        ".sn{font-family:'Inter','Segoe UI',Helvetica,Arial,sans-serif;font-weight:700}",
        f".s{{font-size:14px;fill:{c['fg']}}} .nm{{font-size:22px;fill:{c['fg']}}}",
        f".k{{fill:{c['key']};font-weight:700}} .d{{fill:{c['dim']}}} .v{{fill:{c['fg']}}} .n{{fill:{c['fg']}}} .m2{{fill:{c['mute']}}}",
        f".t{{fill:{c['fg']};font-weight:800}}",
        "@keyframes rise{from{opacity:0;transform:translateX(6px)}to{opacity:1;transform:none}}",
        RM,
    ]


def open_svg(w: int, h: int, label: str, c: dict, extra_css: list[str]) -> list[str]:
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">',
            "<style>", *css(c), *extra_css, "</style>",
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1"/>']


def close_svg(out: list[str]) -> str:
    out.append("</svg>")
    svg = "\n".join(out) + "\n"
    ET.fromstring(svg)  # strict XML or the build fails
    assert "<script" not in svg.lower()
    return svg


def pulse(color: str, path: str, cycle: float, begin: float, s: float, e: float) -> str:
    """One dot that travels `path` during [s, e] of each cycle and is invisible the rest of the time."""
    s = max(s, 0.001)
    return (f'<g class="pulse" opacity="0"><circle r="5" fill="{color}" fill-opacity=".2"/><circle r="2.5" fill="{color}"/>'
            f'<animateMotion dur="{cycle}s" begin="{begin}s" repeatCount="indefinite" calcMode="linear" '
            f'keyPoints="0;0;1;1" keyTimes="0;{s};{e};1" path="{path}"/>'
            f'<animate attributeName="opacity" dur="{cycle}s" begin="{begin}s" repeatCount="indefinite" '
            f'values="0;0;1;1;0;0" keyTimes="0;{s};{s + .03:.3f};{e - .03:.3f};{e};1"/></g>')


# ---------- banner ----------

def banner(theme: str) -> str:
    c = THEMES[theme]
    W, H, M = 900, 124, 32
    title, sub = "RAHUL K J // KR0WD", "Four public systems. One enforced invariant each."
    tw = len(title) * 0.6 * 40
    out = open_svg(W, H, "Rahul K J, KR0WD: four public systems, one enforced invariant each", c, [
        "@keyframes wipe{from{clip-path:inset(0 100% 0 0) fill-box}to{clip-path:inset(0 0 0 0) fill-box}}",
        f"@keyframes bar{{from{{transform:translateX(0)}}to{{transform:translateX({tw:.1f}px)}}}}",
        "@keyframes gone{from{opacity:1}to{opacity:0}}",
        f".title{{animation:wipe .9s {EASE} both}}",
        f".bar{{animation:bar .9s {EASE} both,gone .2s linear .9s both}}",
        f".sub{{animation:rise .3s {EASE} .9s both}}",
    ])
    out += [
        T(M, 64, [("t", title)], "m title", 40),
        f'<g class="bar"><rect x="{M - 4}" y="30" width="10" height="44" fill="{c["key"]}" fill-opacity=".2"/>'
        f'<rect x="{M}" y="32" width="3" height="40" fill="{c["key"]}"/></g>',
        f'<text x="{M}" y="98" font-size="15" class="sn m2 sub">{escape(sub)}</text>',
    ]
    return close_svg(out)


# ---------- spec card ----------

def spec_rows(repos: list[dict], date: str) -> list[tuple[str, str]]:
    own = [r for r in repos if not r["fork"]]
    stars = sum(r["stargazers_count"] for r in own)
    return [
        ("Role", "AI Systems & Backend Engineer"),
        ("Domain", "Guardrailed Agents, RAG, LLMOps, Streaming ML"),
        ("Languages", "Python, TypeScript, SQL, Bash"),
        ("AI.Runtime", "LangGraph, pgvector, Pydantic, MLflow, NIM"),
        ("Infra.Data", "FastAPI, Kafka, PostgreSQL, Docker, Actions"),
        ("Invariants", "Citation Gates, SSRF Guard, Spend Caps, DLQ"),
        ("Verification", "945+ automated tests across CI-gated releases"),
        ("Public.Repos", f"{len(repos)} ({len(own)} original), {stars} stars"),
        ("Last.Sync", f"{date} UTC"),
    ]


def card(theme: str, rows: list[tuple[str, str]]) -> str:
    c = THEMES[theme]
    W, H, M = 900, 340, 32
    out = open_svg(W, H, "kr0wd@systems profile card", c, [
        "@keyframes blink{0%,49.9%{opacity:1}50%,100%{opacity:0}}",
        f".row{{animation:rise .28s {EASE} both}}",
        *[f".row-{i}{{animation-delay:{1000 + i * 45}ms}}" for i in range(len(rows) + 2)],
        f".cur{{fill:{c['key']};animation:rise .28s {EASE} 1s both,blink 1s steps(2,start) 1.3s infinite}}",
    ])
    cell, x0, y0, off = 10, M, 32, 3
    runs = []
    for i, ch in enumerate("KR0WD"):
        for r, bits in enumerate(GLYPHS[ch]):
            for m in re.finditer("1+", bits):
                runs.append((x0 + (i * 6 + m.start()) * cell, y0 + r * cell, len(m.group()) * cell))
    rect = lambda x, y, w, d, fill: f'<rect x="{x + d}" y="{y + d}" width="{w}" height="{cell}" fill="{fill}"/>'
    out += [
        f'<line x1="{LEFT + 0.5}" y1="1" x2="{LEFT + 0.5}" y2="{H - 1}" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>',
        '<g shape-rendering="crispEdges">',
        *[rect(x, y, w, off, c["dim"]) for x, y, w in runs],  # extruded shadow
        *[rect(x, y, w, 0, c["key"]) for x, y, w in runs],
        "</g>",
        f'<text x="{x0}" y="132" class="sn s">Rahul K J</text>',
        T(x0, 168, [("m2", "RELIABILITY CONTROL LOOP")], "m", 12),
    ]

    # three-stage loop with a return path from stage 3 to stage 1
    bx, bw, bh, tops = M, 230, 30, (180, 226, 272)
    cx, rx_ = bx + bw / 2, 300
    mid = [t + bh / 2 for t in tops]
    out.append(f'<path d="M{bx + bw},{mid[2]} H{rx_} V{mid[0]} H{bx + bw + 7}" fill="none" stroke="{c["dim"]}" stroke-width="1"/>')
    out.append(f'<polygon points="{bx + bw},{mid[0]} {bx + bw + 7},{mid[0] - 3.5} {bx + bw + 7},{mid[0] + 3.5}" fill="{c["dim"]}"/>')
    for i, label in enumerate(LOOP):
        t = tops[i]
        out.append(f'<rect x="{bx + 0.5}" y="{t + 0.5}" width="{bw}" height="{bh}" rx="3" fill="none" stroke="{c["line"]}" stroke-width="1"/>')
        out.append(f'<rect x="{bx}" y="{t + 6}" width="2" height="{bh - 12}" fill="{c["key"]}"/>')
        out.append(T(bx + 14, t + 19, [("m2", f"0{i + 1} "), ("n", label)], "m", 13))
        if i < 2:
            out.append(f'<line x1="{cx}" y1="{t + bh}" x2="{cx}" y2="{tops[i + 1] - 7}" stroke="{c["dim"]}" stroke-width="1"/>')
            out.append(f'<polygon points="{cx},{tops[i + 1]} {cx - 3.5},{tops[i + 1] - 7} {cx + 3.5},{tops[i + 1] - 7}" fill="{c["dim"]}"/>')
    # one signal at a time: stage 1 -> 2 -> 3 -> back to 1, once the readout has booted
    out.append(pulse(c["key"], f"M{cx},{tops[0] + bh} V{tops[1]}", 4.5, 2.2, 0, .2))
    out.append(pulse(c["key"], f"M{cx},{tops[1] + bh} V{tops[2]}", 4.5, 2.2, .2, .4))
    out.append(pulse(c["key"], f"M{bx + bw},{mid[2]} H{rx_} V{mid[0]} H{bx + bw}", 4.5, 2.2, .4, .75))

    rx, y = LEFT + 24, 52
    out.append(T(rx, y, [("t", "kr0wd@systems")], "m row row-0"))
    out.append(f'<text x="{rx + 13 * 7.8 + 2:.1f}" y="{y}" font-size="13" class="m cur">\u258b</text>')
    out.append(T(rx, y + 24, [("d", "-" * 13)], "m row row-1"))
    for i, (key, val) in enumerate(rows):
        dots = "." * (PREFIX - len(key) - 2)
        assert len(dots) >= 3, key
        out.append(T(rx, y + 56 + i * 24, [("k", key), ("d", f" {dots} "), ("v", val)], f"m row row-{i + 2}"))
    return close_svg(out)


# ---------- project cards ----------

def project(theme: str, idx: int, spec: tuple) -> str:
    slug, cat, name, desc, nodes = spec
    c = THEMES[theme]
    W, H, M = 442, 195, 24
    out = open_svg(W, H, f"{name}: {cat.lower()}", c, [])
    for bx, by, sx, sy in ((7, 7, 1, 1), (W - 7, H - 7, -1, -1)):
        out.append(f'<path d="M{bx + 10 * sx},{by} H{bx} V{by + 10 * sy}" fill="none" stroke="{c["key"]}" stroke-width="1"/>')
    out.append(T(M, 34, [("k", cat)], "m", 12))
    out.append(f'<text x="{M}" y="64" class="sn nm">{escape(name)}</text>')
    for i, line in enumerate(desc):
        out.append(T(M, 90 + i * 18, [("m2", line)], "m", 13))
    out.append(f'<line x1="{M}" y1="122" x2="{W - M}" y2="122" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>')

    n, span = len(nodes), (W - 2 * M) / len(nodes)
    xs = [M + span * (i + 0.5) for i in range(n)]
    ny = 144
    flow = f"M{xs[0]:.1f},{ny} H{xs[-1]:.1f}"
    out.append(f'<path d="{flow}" stroke="{c["dim"]}" stroke-width="1" fill="none"/>')
    for x, labels in zip(xs, nodes):
        out.append(f'<circle cx="{x:.1f}" cy="{ny}" r="4" fill="{c["bg"]}" stroke="{c["key"]}" stroke-width="1.5"/>')
        for j, label in enumerate(labels):
            out.append(T(round(x, 1), 166 + j * 13, [("n" if j == 0 else "m2", label)], "m", 11, "middle"))
    out.append(pulse(c["key"], flow, 4.0, 2.6 + idx * 0.35, 0, .5))
    return close_svg(out)


# ---------- README table + entry point ----------

def foundational_table(repos: list[dict]) -> str:
    by_name = {r["name"]: r for r in repos if not r["fork"]}
    names = list(FOUNDATIONAL) + [n for n in by_name if n not in FOUNDATIONAL and n not in FLAGSHIP and by_name[n].get("description")]
    rows = ["| Repository | Language | Description |", "| :--- | :--- | :--- |"]
    for n in names:
        r = by_name.get(n)
        if r is None or not r.get("language"):
            print(f"skipped {n}: not found or no language", flush=True)
            continue
        desc = FOUNDATIONAL.get(n) or r["description"].strip()
        rows.append(f"| [{n}]({r['html_url']}) | {r['language']} | {desc} |")
    return "\n".join(rows)


def write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main() -> None:
    repos = fetch_repos()
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = spec_rows(repos, date)
    os.makedirs("assets", exist_ok=True)
    for theme in THEMES:
        write(f"assets/banner-{theme}.svg", banner(theme))
        write(f"assets/card-{theme}.svg", card(theme, rows))
        for i, spec in enumerate(PROJECTS):
            write(f"assets/proj-{spec[0]}-{theme}.svg", project(theme, i, spec))

    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    block = f"<!-- FOUNDATIONAL:START -->\n{foundational_table(repos)}\n<!-- FOUNDATIONAL:END -->"
    readme, n = re.subn(r"<!-- FOUNDATIONAL:START -->.*?<!-- FOUNDATIONAL:END -->", lambda _: block, readme, flags=re.DOTALL)
    assert n == 1, "README foundational markers missing"
    write("README.md", readme)


if __name__ == "__main__":
    main()
