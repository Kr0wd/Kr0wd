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
    "light": dict(bg="#ffffff", line="#d0d7de", fg="#1f2328", key="#0969da", dim="#afb8c1", mute="#59636e", ok="#1a7f37",
                  g1="#eaeef2", g2="#d0d7de"),
}

# Facts checked against each repository's contents; GitHub carries no description for most of them.
FOUNDATIONAL = {
    "webguard-extension": "Browser extension that scores URLs for phishing and malware with a CNN-BiLSTM, SVM and XGBoost stacked ensemble behind a Flask inference server.",
    "cartoon-portfolio": "Static HTML, CSS and JavaScript portfolio site showcasing graphic design work such as event posters and logos.",
    "taxule_tax": "Marketing site for Taxule built with Next.js 16, TypeScript and Tailwind.",
    "project-page-template": "Single-file HTML template for writing up a project, with a screenshot carousel and notes sections.",
    "SS": "Two-pass assembler and macro processor lab programs in C, with symbol and opcode tables.",
    "algorush": "React and Vite route-planning interface comparing cab, metro and bus options on a map.",
    "labcodes": "Operating-systems lab programs in C: CPU scheduling, paging, banker's algorithm and producer-consumer.",
    "Lab-Codes": "Data structure programs in C (stacks, queues, linked lists, trees, graphs, sorting) and Java exercises.",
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
     ("Evidence-cited root causes; recovery runs only after", "an approver signs off, once, from an allow-list."),
     [("Telemetry",), ("Hypothesis",), ("Citation", "Gate"), ("Allowlisted", "Recovery")]),
    ("aegisgraph", "STATEFUL RAG", "AegisGraph",
     ("Evidence, verdict and AI narrative stay separate;", "the verdict comes from deterministic rules."),
     [("Indicator",), ("SSRF", "Guard"), ("LangGraph", "+ pgvector"), ("Risk", "Score")]),
    ("modelproof", "LLMOPS CI GATE", "ModelProof",
     ("Fails the build when a prompt or model swap", "regresses quality, cost or latency."),
     [("Candidate",), ("6", "Evaluators"), ("Spend", "Cap"), ("Exit", "0/1/2/3")]),
    ("streamforge", "STREAMING ML", "StreamForge",
     ("Bad events park in a dead-letter topic; offsets and", "events commit in one Postgres transaction."),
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
        f".s{{font-family:'Inter','Segoe UI',Helvetica,Arial,sans-serif;font-size:13px;font-weight:600;fill:{c['fg']}}}",
        f".k{{fill:{c['key']};font-weight:700}} .d{{fill:{c['dim']}}} .v{{fill:{c['fg']}}}",
        f".h{{fill:{c['ok']};font-weight:700}} .n{{fill:{c['fg']}}} .m2{{fill:{c['mute']}}} .g{{fill:{c['ok']};font-weight:700}}",
        f".t{{fill:{c['fg']};font-weight:800}} .b{{font-weight:700}}",
    ]


def open_svg(w: int, h: int, label: str, c: dict, extra_css: list[str]) -> list[str]:
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">',
            "<style>", *css(c), *extra_css, "</style>"]


def close_svg(out: list[str]) -> str:
    out.append("</svg>")
    svg = "\n".join(out) + "\n"
    ET.fromstring(svg)  # strict XML or the build fails
    assert "<script" not in svg.lower()
    return svg


def pulse(color: str, path: str, dur: float, begin: float) -> str:
    """Glowing dot travelling along a path, fading in and out at the ends."""
    return (f'<g opacity="0"><circle r="5" fill="{color}" fill-opacity=".25"/><circle r="2.5" fill="{color}"/>'
            f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/>'
            f'<animate attributeName="opacity" dur="{dur}s" begin="{begin}s" repeatCount="indefinite" '
            f'values="0;1;1;0" keyTimes="0;0.15;0.85;1"/></g>')


def beacon(cx: float, cy: float, color: str, begin: float = 0) -> str:
    return (f'<circle cx="{cx}" cy="{cy}" r="3.5" fill="{color}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="3.5" fill="none" stroke="{color}" stroke-width="1.5" opacity="0">'
            f'<animate attributeName="r" values="3.5;10" dur="2s" begin="{begin}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.7;0" dur="2s" begin="{begin}s" repeatCount="indefinite"/></circle>')


# ---------- banner ----------

def banner(theme: str) -> str:
    c = THEMES[theme]
    W, H = 900, 220
    title, sub = "RAHUL K J // KR0WD", "AI SYSTEMS & DISTRIBUTED INFRASTRUCTURE ENGINEER"
    tw = len(title) * 0.6 * 34
    minor = "".join(f"M{i} 0V100M0 {i}H100" for i in range(20, 100, 20))
    out = open_svg(W, H, "Rahul K J, KR0WD: AI systems and distributed infrastructure engineer", c, [
        "@media (prefers-reduced-motion:reduce){.sweep{display:none}}"])
    out += [
        "<defs>",
        f'<pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse">'
        f'<path d="{minor}" stroke="{c["g1"]}" stroke-width="1" fill="none"/>'
        f'<path d="M0 0H100M0 0V100" stroke="{c["g2"]}" stroke-width="1" fill="none"/></pattern>',
        f'<linearGradient id="beam"><stop offset="0" stop-color="{c["key"]}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{c["key"]}" stop-opacity="0.16"/><stop offset="1" stop-color="{c["key"]}" stop-opacity="0"/></linearGradient>',
        f'<clipPath id="card"><rect width="{W}" height="{H}" rx="6"/></clipPath>',
        f'<clipPath id="reveal"><rect x="40" y="36" width="0" height="48">'
        f'<animate attributeName="width" from="0" to="{tw:.1f}" dur="1.1s" fill="freeze"/></rect></clipPath>',
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="6" fill="{c["bg"]}"/>',
        f'<rect width="{W}" height="{H}" rx="6" fill="url(#grid)"/>',
        '<g clip-path="url(#card)"><g transform="skewX(-20)" class="sweep">'
        '<rect x="-260" y="0" width="240" height="220" fill="url(#beam)">'
        '<animateTransform attributeName="transform" type="translate" from="0 0" to="1400 0" dur="5s" repeatCount="indefinite"/></rect></g></g>',
        f'<g clip-path="url(#reveal)">{T(40, 72, [("t", title)], "m", 34)}</g>',
        # leading edge: glowing bar sweeps with the reveal, then blinks like a cursor
        f'<g><rect x="36" y="40" width="10" height="38" fill="{c["ok"]}" fill-opacity=".25"/>'
        f'<rect x="40" y="42" width="3" height="34" fill="{c["key"]}"/>'
        f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{tw:.1f} 0" dur="1.1s" fill="freeze"/>'
        f'<animate attributeName="opacity" values="1;0" keyTimes="0;0.5" calcMode="discrete" dur="1s" begin="1.1s" repeatCount="indefinite"/></g>',
        f'<g opacity="0">{T(40, 104, [("m2", sub)], "m", 14)}'
        '<animate attributeName="opacity" from="0" to="1" begin="1.1s" dur="0.45s" fill="freeze"/>'
        '<animateTransform attributeName="transform" type="translate" from="-10 0" to="0 0" begin="1.1s" dur="0.45s" fill="freeze"/></g>',
        f'<line x1="40" y1="130" x2="{W - 40}" y2="130" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>',
    ]

    pts = [(40 + i * 10, round(186 - abs(math.sin(i * 0.7)) * 22 - (8 if i % 5 == 0 else 0), 1)) for i in range(27)]
    poly = " ".join(f"{x},{y}" for x, y in pts)
    out += [
        f'<polyline points="{poly}" fill="none" stroke="{c["dim"]}" stroke-width="1.2" stroke-linejoin="round"/>',
        f'<polyline points="{poly}" fill="none" stroke="{c["key"]}" stroke-width="1.6" stroke-linejoin="round" stroke-dasharray="90 60">'
        '<animate attributeName="stroke-dashoffset" from="0" to="-150" dur="3s" repeatCount="indefinite"/></polyline>',
    ]
    status = [("OPSPILOT", "ONLINE", c["ok"]), ("AEGISGRAPH", "ONLINE", c["ok"]),
              ("MODELPROOF", "GATED", c["key"]), ("STREAMFORGE", "STREAMING", c["ok"])]
    for i, (name, state, col) in enumerate(status):
        x, y = (340, 160) if i % 2 == 0 else (610, 160)
        if i >= 2:
            y = 190
        out.append(beacon(x, y - 4, col, i * 0.5))
        out.append(T(x + 16, y, [("n", name + " "), ("g", f"[{state}]")], "m", 12))
    out.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="{c["line"]}" stroke-width="1"/>')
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
    W, H = 900, 340
    out = open_svg(W, H, "kr0wd@systems profile card", c, [
        "@keyframes lineIn{from{opacity:0;transform:translateX(6px)}to{opacity:1;transform:translateX(0)}}",
        "@keyframes blink{0%,49.9%{opacity:1}50%,100%{opacity:0}}",
        "@keyframes ringPulse{0%,100%{stroke-opacity:.15}50%{stroke-opacity:.6}}",
        # "both" keeps a row hidden during its stagger delay, then holds the final state
        ".row{animation:lineIn .28s ease-out both}",
        *[f".row-{i}{{animation-delay:{i * 45}ms}}" for i in range(len(rows) + 2)],
        f".cur{{fill:{c['ok']};animation:blink 1s steps(2,start) infinite}}",
        f".ring{{fill:none;stroke:{c['key']};stroke-width:1;animation:ringPulse 4s ease-in-out infinite}}",
        "@media (prefers-reduced-motion:reduce){.row,.cur,.ring{animation:none}}",
    ])
    cell, x0, y0, off = 10, 35, 34, 3
    runs = []
    for i, ch in enumerate("KR0WD"):
        for r, bits in enumerate(GLYPHS[ch]):
            for m in re.finditer("1+", bits):
                runs.append((x0 + (i * 6 + m.start()) * cell, y0 + r * cell, len(m.group()) * cell))
    rect = lambda x, y, w, d, fill: f'<rect x="{x + d}" y="{y + d}" width="{w}" height="{cell}" fill="{fill}"/>'
    out += [
        "<defs>",
        '<linearGradient id="shim"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/>'
        '<stop offset="0.5" stop-color="#ffffff" stop-opacity="0.6"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>',
        '<mask id="glyphs">' + "".join(rect(x, y, w, 0, "#ffffff") for x, y, w in runs) + "</mask>",
        "</defs>",
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1"/>',
        f'<line x1="{LEFT + 0.5}" y1="1" x2="{LEFT + 0.5}" y2="{H - 1}" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>',
        '<g shape-rendering="crispEdges">',
        *[rect(x, y, w, off, c["dim"]) for x, y, w in runs],  # extruded shadow
        *[rect(x, y, w, 0, c["key"]) for x, y, w in runs],
        "</g>",
        # shimmer band confined to the glyphs by the mask
        '<g mask="url(#glyphs)"><g transform="skewX(-20)"><rect x="-90" y="30" width="70" height="80" fill="url(#shim)">'
        '<animateTransform attributeName="transform" type="translate" values="0 0;460 0;460 0" keyTimes="0;0.6;1" dur="4s" repeatCount="indefinite"/></rect></g></g>',
        f'<rect class="ring" x="{x0 - 12}" y="{y0 - 12}" width="{29 * cell + off + 24}" height="{7 * cell + off + 24}" rx="4"/>',
        f'<text x="{x0}" y="140" class="s">Rahul K J</text>',
        T(x0, 172, [("m2", "RELIABILITY CONTROL LOOP")], "m", 11),
    ]

    # three-stage loop: stage boxes, connectors, a return path from stage 3 to stage 1, and travelling pulses
    bx, bw, bh, tops = 35, 230, 32, (182, 230, 278)
    cx = bx + bw / 2
    out.append(f'<path d="M{bx + bw},{tops[2] + bh / 2} H300 V{tops[0] + bh / 2} H{bx + bw + 8}" fill="none" stroke="{c["dim"]}" stroke-width="1"/>')
    out.append(f'<polygon points="{bx + bw},{tops[0] + bh / 2} {bx + bw + 7},{tops[0] + bh / 2 - 3.5} {bx + bw + 7},{tops[0] + bh / 2 + 3.5}" fill="{c["dim"]}"/>')
    for i, label in enumerate(LOOP):
        t = tops[i]
        out.append(f'<rect x="{bx + 0.5}" y="{t + 0.5}" width="{bw}" height="{bh}" rx="3" fill="none" stroke="{c["line"]}" stroke-width="1"/>')
        out.append(f'<rect x="{bx}" y="{t + 6}" width="2" height="{bh - 12}" fill="{c["key"]}"/>')
        out.append(T(bx + 14, t + 20, [("m2", f"0{i + 1} "), ("n", label)], "m", 12))
        if i < 2:
            out.append(f'<line x1="{cx}" y1="{t + bh}" x2="{cx}" y2="{tops[i + 1] - 7}" stroke="{c["dim"]}" stroke-width="1"/>')
            out.append(f'<polygon points="{cx},{tops[i + 1]} {cx - 3.5},{tops[i + 1] - 7} {cx + 3.5},{tops[i + 1] - 7}" fill="{c["dim"]}"/>')
    out.append(pulse(c["ok"], f"M{cx},{tops[0] + bh} V{tops[1]}", 1.2, 0))
    out.append(pulse(c["key"], f"M{cx},{tops[1] + bh} V{tops[2]}", 1.2, 0.4))
    out.append(pulse(c["ok"], f"M{bx + bw},{tops[2] + bh / 2} H300 V{tops[0] + bh / 2} H{bx + bw}", 1.8, 0.8))

    rx, y = LEFT + 24, 52
    out.append(T(rx, y, [("h", "kr0wd@systems")], "m row row-0"))
    out.append(f'<text x="{rx + 13 * 7.8 + 2:.1f}" y="{y}" font-size="13" class="m cur">▋</text>')
    out.append(T(rx, y + 24, [("d", "-" * 13)], "m row row-1"))
    for i, (key, val) in enumerate(rows):
        dots = "." * (PREFIX - len(key) - 2)
        assert len(dots) >= 3, key
        out.append(T(rx, y + 56 + i * 24, [("k", key), ("d", f" {dots} "), ("v", val)], f"m row row-{i + 2}"))
    return close_svg(out)


# ---------- project cards ----------

def project(theme: str, spec: tuple) -> str:
    slug, cat, name, desc, nodes = spec
    c = THEMES[theme]
    W, H = 442, 195
    out = open_svg(W, H, f"{name}: {cat.lower()}", c, [])
    out.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="4" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1"/>')
    for bx, by, sx, sy in ((7, 7, 1, 1), (W - 7, 7, -1, 1), (7, H - 7, 1, -1), (W - 7, H - 7, -1, -1)):
        out.append(f'<path d="M{bx + 10 * sx},{by} H{bx} V{by + 10 * sy}" fill="none" stroke="{c["key"]}" stroke-width="1"/>')
    out.append(T(24, 36, [("k", cat)], "m", 11))
    out.append(beacon(W - 26, 32, c["ok"]))
    out.append(T(24, 68, [("t", name)], "m", 22))
    for i, line in enumerate(desc):
        out.append(T(24, 92 + i * 16, [("m2", line)], "m", 12))
    out.append(f'<line x1="24" y1="118" x2="{W - 24}" y2="118" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>')

    n, span = len(nodes), (W - 48) / len(nodes)
    xs = [24 + span * (i + 0.5) for i in range(n)]
    ny = 140
    flow = f"M{xs[0]:.1f},{ny} H{xs[-1]:.1f}"
    out.append(f'<path d="{flow}" stroke="{c["dim"]}" stroke-width="1" fill="none"/>')
    out.append(f'<path d="{flow}" stroke="{c["key"]}" stroke-width="1.5" fill="none" stroke-dasharray="4 6">'
               '<animate attributeName="stroke-dashoffset" from="0" to="-10" dur="0.8s" repeatCount="indefinite"/></path>')
    out.append(pulse(c["ok"], flow, 3, 0))
    for x, labels in zip(xs, nodes):
        out.append(f'<circle cx="{x:.1f}" cy="{ny}" r="4" fill="{c["bg"]}" stroke="{c["key"]}" stroke-width="1.5"/>')
        for j, label in enumerate(labels):
            out.append(T(round(x, 1), 160 + j * 12, [("n" if j == 0 else "m2", label)], "m", 10, "middle"))
    return close_svg(out)


# ---------- README table + entry point ----------

def foundational_table(repos: list[dict]) -> str:
    by_name = {r["name"]: r for r in repos if not r["fork"]}
    names = list(FOUNDATIONAL) + [n for n in by_name if n not in FOUNDATIONAL and n not in FLAGSHIP and by_name[n].get("description")]
    rows = ["| Repository | Description | Language |", "| :--- | :--- | :--- |"]
    for n in names:
        r = by_name.get(n)
        if r is None or not r.get("language"):
            print(f"skipped {n}: not found or no language", flush=True)
            continue
        desc = FOUNDATIONAL.get(n) or r["description"].strip()
        rows.append(f"| [{n}]({r['html_url']}) | {desc} | {r['language']} |")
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
        for spec in PROJECTS:
            write(f"assets/proj-{spec[0]}-{theme}.svg", project(theme, spec))

    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    block = f"<!-- FOUNDATIONAL:START -->\n{foundational_table(repos)}\n<!-- FOUNDATIONAL:END -->"
    readme, n = re.subn(r"<!-- FOUNDATIONAL:START -->.*?<!-- FOUNDATIONAL:END -->", lambda _: block, readme, flags=re.DOTALL)
    assert n == 1, "README foundational markers missing"
    write("README.md", readme)


if __name__ == "__main__":
    main()
