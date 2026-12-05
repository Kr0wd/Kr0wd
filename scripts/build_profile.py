"""Render the profile SVGs (banner, spec card, stack bento, project and WebGuard cards; dark and light) and the README foundational table.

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
EASE22 = "cubic-bezier(.22,1,.36,1)"
RM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.pulse{display:none}}"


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
        "@keyframes spring{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}",
        "@keyframes radar{0%{opacity:.7;transform:scale(1)}100%{opacity:0;transform:scale(3)}}",
        "@keyframes halo{0%,100%{opacity:.25;transform:scale(1)}50%{opacity:.85;transform:scale(1.35)}}",
        "@keyframes breathe{0%,100%{opacity:.15}50%{opacity:.85}}",
        "@keyframes cfade{0%,100%{opacity:1}50%{opacity:.1}}",
        "@keyframes flow10{to{stroke-dashoffset:-20}} @keyframes flow8{to{stroke-dashoffset:-16}}",
        "@keyframes sweepx{from{transform:translateX(-200px)}to{transform:translateX(1000px)}}",
        "@keyframes msweep{0%{transform:translateX(0)}60%,100%{transform:translateX(460px)}}",
        "@keyframes stage{0%,100%{opacity:0}6%,26%{opacity:1}32%{opacity:0}}",
        "@keyframes node{0%{opacity:0}4%{opacity:1}14%,100%{opacity:0}}",
        ".o{transform-box:fill-box;transform-origin:center}",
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
    W, H, M = 900, 220, 32
    title, sub = "RAHUL K J // KR0WD", "Four public systems. One enforced invariant each."
    glint = c["fg"] if theme == "dark" else c["key"]
    xs = [M + i * (W - 2 * M) / 3 for i in range(4)]
    CY = 168  # conduit baseline
    out = open_svg(W, H, "Rahul K J, KR0WD: four public systems, one enforced invariant each", c, [
        f".title{{animation:spring .9s {EASE22} both}} .sub{{animation:spring .7s {EASE22} .25s both}}",
        f".flow{{stroke-dasharray:4 6;animation:flow10 2.4s linear infinite both}}",
        ".shim{animation:sweepx 3.2s ease-in-out infinite both}",
        ".halo{animation:radar 2.8s ease-out infinite both}",
        *[f".nd{i}{{animation:halo 2.4s ease-in-out {i * 0.6}s infinite both}}" for i in range(4)],
    ])
    out += [
        "<defs>",
        # 40px blueprint grid: faint base, plus a masked copy that a moving gradient band lights up
        f'<pattern id="gb" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{c["g1"]}" stroke-width="1"/></pattern>',
        '<pattern id="gw" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#fff" stroke-width="1"/></pattern>',
        f'<mask id="gm"><rect width="{W}" height="{H}" fill="url(#gw)"/></mask>',
        # specular band; gradientTransform (SMIL) glides it across the frame, easing in and out, then rests
        f'<linearGradient id="spec" gradientUnits="userSpaceOnUse" x1="-260" y1="0" x2="0" y2="120">'
        f'<stop offset="0" stop-color="{glint}" stop-opacity="0"/><stop offset="0.5" stop-color="{glint}" stop-opacity="0.95"/>'
        f'<stop offset="1" stop-color="{glint}" stop-opacity="0"/>'
        '<animateTransform attributeName="gradientTransform" type="translate" values="0 0;1200 0;1200 0" keyTimes="0;0.8;1" '
        'calcMode="spline" keySplines="0.42 0 0.58 1;0 0 1 1" dur="6s" repeatCount="indefinite"/></linearGradient>',
        f'<linearGradient id="shg"><stop offset="0" stop-color="{c["key"]}" stop-opacity="0"/><stop offset="0.5" stop-color="{c["key"]}" stop-opacity="0.9"/>'
        f'<stop offset="1" stop-color="{c["key"]}" stop-opacity="0"/></linearGradient>',
        f'<clipPath id="rule"><rect x="{M}" y="{CY - 12}" width="{W - 2 * M}" height="24"/></clipPath>',
        "</defs>",
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="5" fill="url(#gb)"/>',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="5" fill="url(#spec)" mask="url(#gm)" opacity=".55"/>',
        T(M, 96, [("t", title)], "m title", 48),
        f'<text x="{M}" y="134" font-size="16" class="sn m2 sub">{escape(sub)}</text>',
        # live indicator: steady dot with an expanding ring
        f'<circle cx="{W - M - 8}" cy="40" r="4" fill="{c["key"]}"/>',
        f'<circle class="o halo" cx="{W - M - 8}" cy="40" r="4" fill="none" stroke="{c["key"]}" stroke-width="1.5" opacity="0"/>',
        # system connector: rule, flowing dash stream, travelling shimmer, four pulsing nodes
        f'<line x1="{M}" y1="{CY}" x2="{W - M}" y2="{CY}" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>',
        f'<line class="flow" x1="{M}" y1="{CY}" x2="{W - M}" y2="{CY}" stroke="{c["key"]}" stroke-width="1.5"/>',
        f'<g clip-path="url(#rule)"><rect class="shim" x="0" y="{CY - 2}" width="160" height="4" fill="url(#shg)"/></g>',
    ]
    for i, x in enumerate(xs):
        out.append(f'<circle class="o nd{i}" cx="{x:.1f}" cy="{CY}" r="6" fill="none" stroke="{c["key"]}" stroke-width="1" opacity="0"/>')
        out.append(f'<circle cx="{x:.1f}" cy="{CY}" r="3.5" fill="{c["bg"]}" stroke="{c["key"]}" stroke-width="1.5"/>')
        name, anc = ("OpsPilot", "AegisGraph", "ModelProof", "StreamForge")[i], ("start", "middle", "middle", "end")[i]
        out.append(T(round(x, 1), CY + 28, [("m2", name)], "m", 12, anc))
    out.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="url(#spec)" stroke-width="1"/>')
    return close_svg(out)


# ---------- spec card ----------

def spec_rows(repos: list[dict], date: str) -> list[tuple[str, str]]:
    own = [r for r in repos if not r["fork"]]
    stars = sum(r["stargazers_count"] for r in own)
    return [
        ("Role", "AI Systems, Backend & Visual Design Engineer"),
        ("Domain", "Guardrailed Agents, RAG, LLMOps, Streaming ML"),
        ("Languages", "Python, TypeScript, JavaScript, SQL, C, Bash"),
        ("AI.Runtime", "LangGraph, pgvector, Pydantic, MLflow, NIM"),
        ("Infra.Data", "FastAPI, Kafka, PostgreSQL, Docker, Actions"),
        ("Invariants", "Citation Gates, SSRF Guard, Spend Caps, DLQ"),
        ("Recognition", "IEEE Published \u00b7 ICIET 1st Prize (Cybersecurity)"),
        ("Public.Repos", f"{len(repos)} ({len(own)} original), {stars} stars"),
        ("Last.Sync", f"{date} UTC"),
    ]


def card(theme: str, rows: list[tuple[str, str]]) -> str:
    c = THEMES[theme]
    W, H, M = 900, 340, 32
    out = open_svg(W, H, "kr0wd@systems profile card", c, [
        f".row{{animation:spring .5s {EASE22} both}}",
        *[f".row-{i}{{animation-delay:{300 + i * 45}ms}}" for i in range(len(rows) + 2)],
        f".cur{{fill:{c['key']};animation:spring .5s {EASE22} .3s both,cfade 1.1s ease-in-out .9s infinite both}}",
        ".brd{animation:breathe 4s ease-in-out infinite both}",
        ".msw{animation:msweep 5s ease-in-out infinite both}",
        ".fl{stroke-dasharray:4 4;animation:flow8 1.6s linear infinite both}",
        *[f".st{i}{{animation:stage 4.5s linear {i * 1.5}s infinite both}}" for i in range(3)],
    ])
    cell, x0, y0, off = 10, M, 32, 3
    runs = []
    for i, ch in enumerate("KR0WD"):
        for r, bits in enumerate(GLYPHS[ch]):
            for m in re.finditer("1+", bits):
                runs.append((x0 + (i * 6 + m.start()) * cell, y0 + r * cell, len(m.group()) * cell))
    rect = lambda x, y, w, d, fill: f'<rect x="{x + d}" y="{y + d}" width="{w}" height="{cell}" fill="{fill}"/>'
    out += [
        "<defs>",
        '<linearGradient id="shim"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/>'
        '<stop offset="0.5" stop-color="#ffffff" stop-opacity="0.65"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>',
        '<mask id="glyphs">' + "".join(rect(x, y, w, 0, "#ffffff") for x, y, w in runs) + "</mask>",
        "</defs>",
        f'<line x1="{LEFT + 0.5}" y1="1" x2="{LEFT + 0.5}" y2="{H - 1}" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>',
        '<g shape-rendering="crispEdges">',
        *[rect(x, y, w, off, c["dim"]) for x, y, w in runs],  # extruded shadow
        *[rect(x, y, w, 0, c["key"]) for x, y, w in runs],
        "</g>",
        # diagonal specular sweep, confined to the glyphs
        '<g mask="url(#glyphs)"><g transform="skewX(-20)"><rect class="msw" x="-90" y="30" width="70" height="80" fill="url(#shim)"/></g></g>',
        f'<text x="{x0}" y="132" class="sn s">Rahul K J</text>',
        T(x0, 168, [("m2", "RELIABILITY CONTROL LOOP")], "m", 12),
        # framing border and corner reticles breathe together
        f'<rect class="brd" x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="{c["key"]}" stroke-width="1" opacity=".15"/>',
    ]
    for bx, by, sx, sy in ((7, 7, 1, 1), (W - 7, 7, -1, 1), (7, H - 7, 1, -1), (W - 7, H - 7, -1, -1)):
        out.append(f'<path class="brd" d="M{bx + 10 * sx},{by} H{bx} V{by + 10 * sy}" fill="none" stroke="{c["key"]}" stroke-width="1" opacity=".15"/>')

    # three-stage loop with a return path from stage 3 to stage 1
    bx, bw, bh, tops = M, 230, 30, (180, 226, 272)
    cx, rx_ = bx + bw / 2, 300
    mid = [t + bh / 2 for t in tops]
    ret = f"M{bx + bw},{mid[2]} H{rx_} V{mid[0]} H{bx + bw + 7}"
    out.append(f'<path d="{ret}" fill="none" stroke="{c["dim"]}" stroke-width="1"/>')
    out.append(f'<path class="fl" d="{ret}" fill="none" stroke="{c["key"]}" stroke-width="1" opacity=".8"/>')
    out.append(f'<polygon points="{bx + bw},{mid[0]} {bx + bw + 7},{mid[0] - 3.5} {bx + bw + 7},{mid[0] + 3.5}" fill="{c["dim"]}"/>')
    for i, label in enumerate(LOOP):
        t = tops[i]
        out.append(f'<rect x="{bx + 0.5}" y="{t + 0.5}" width="{bw}" height="{bh}" rx="3" fill="none" stroke="{c["line"]}" stroke-width="1"/>')
        out.append(f'<rect class="st{i}" x="{bx + 0.5}" y="{t + 0.5}" width="{bw}" height="{bh}" rx="3" fill="{c["key"]}" fill-opacity=".08" stroke="{c["key"]}" stroke-width="1" opacity="0"/>')
        out.append(f'<rect x="{bx}" y="{t + 6}" width="2" height="{bh - 12}" fill="{c["key"]}"/>')
        out.append(T(bx + 14, t + 19, [("m2", f"0{i + 1} "), ("n", label)], "m", 13))
        if i < 2:
            out.append(f'<line x1="{cx}" y1="{t + bh}" x2="{cx}" y2="{tops[i + 1] - 7}" stroke="{c["dim"]}" stroke-width="1"/>')
            out.append(f'<line class="fl" x1="{cx}" y1="{t + bh}" x2="{cx}" y2="{tops[i + 1] - 7}" stroke="{c["key"]}" stroke-width="1" opacity=".8"/>')
            out.append(f'<polygon points="{cx},{tops[i + 1]} {cx - 3.5},{tops[i + 1] - 7} {cx + 3.5},{tops[i + 1] - 7}" fill="{c["dim"]}"/>')
    # packets leave each stage just after it lights, and arrive as the next one lights
    out.append(pulse(c["key"], f"M{cx},{tops[0] + bh} V{tops[1]}", 4.5, 0, .27, .37))
    out.append(pulse(c["key"], f"M{cx},{tops[1] + bh} V{tops[2]}", 4.5, 0, .60, .70))
    out.append(pulse(c["key"], f"M{bx + bw},{mid[2]} H{rx_} V{mid[0]} H{bx + bw}", 4.5, 0, .83, .999))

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
    n, span = len(nodes), (W - 2 * M) / len(nodes)
    xs = [M + span * (i + 0.5) for i in range(n)]
    begin, cycle, s0, e0 = 0.8 + idx * 0.25, 4.0, 0.05, 0.95
    node_css = []
    for i, x in enumerate(xs):  # a node flashes as the packet passes it
        t = begin + s0 * cycle + (x - xs[0]) / (xs[-1] - xs[0]) * (e0 - s0) * cycle
        node_css.append(f".nn{i}{{animation:node {cycle}s linear {t - 0.16:.2f}s infinite both}}")
    out = open_svg(W, H, f"{name}: {cat.lower()}", c, [
        f".enter{{animation:spring .8s {EASE22} {idx * 100}ms both}}",
        ".flow{stroke-dasharray:4 6;animation:flow10 2s linear infinite both}",
        f".bk{{animation:radar 2.5s ease-out {idx * 0.3}s infinite both}}",
        *node_css,
    ])
    out.append('<g class="enter">')
    for bx, by, sx, sy in ((7, 7, 1, 1), (W - 7, H - 7, -1, -1)):
        out.append(f'<path d="M{bx + 10 * sx},{by} H{bx} V{by + 10 * sy}" fill="none" stroke="{c["key"]}" stroke-width="1"/>')
    out.append(T(M, 34, [("k", cat)], "m", 12))
    out.append(f'<circle cx="{W - 26}" cy="30" r="3.5" fill="{c["key"]}"/>')
    out.append(f'<circle class="o bk" cx="{W - 26}" cy="30" r="3.5" fill="none" stroke="{c["key"]}" stroke-width="1.5" opacity="0"/>')
    out.append(f'<text x="{M}" y="64" class="sn nm">{escape(name)}</text>')
    for i, line in enumerate(desc):
        out.append(T(M, 90 + i * 18, [("m2", line)], "m", 13))
    out.append(f'<line x1="{M}" y1="122" x2="{W - M}" y2="122" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>')

    ny = 144
    flow = f"M{xs[0]:.1f},{ny} H{xs[-1]:.1f}"
    out.append(f'<path d="{flow}" stroke="{c["dim"]}" stroke-width="1" fill="none"/>')
    out.append(f'<path class="flow" d="{flow}" stroke="{c["key"]}" stroke-width="1.5" fill="none"/>')
    for i, (x, labels) in enumerate(zip(xs, nodes)):
        out.append(f'<circle cx="{x:.1f}" cy="{ny}" r="4" fill="{c["bg"]}" stroke="{c["key"]}" stroke-width="1.5"/>')
        out.append(f'<circle class="o nn{i}" cx="{x:.1f}" cy="{ny}" r="7" fill="{c["key"]}" fill-opacity=".2" stroke="{c["key"]}" stroke-width="1" opacity="0"/>')
        for j, label in enumerate(labels):
            out.append(T(round(x, 1), 166 + j * 13, [("n" if j == 0 else "m2", label)], "m", 11, "middle"))
    out.append(pulse(c["key"], flow, cycle, begin, s0, e0))
    out.append("</g>")
    return close_svg(out)


# ---------- languages & capabilities bento ----------

STACK = [
    ("01 // LANGUAGES", ["Python", "TypeScript", "JavaScript", "SQL", "C", "Bash"]),
    ("02 // AI & RETRIEVAL", ["LangGraph", "pgvector", "Pydantic", "MLflow", "NVIDIA NIM", "XGBoost \u00b7 CNN-BiLSTM"]),
    ("03 // INFRA & DATA", ["FastAPI", "Apache Kafka", "PostgreSQL", "Docker", "GitHub Actions", "Linux / WSL2"]),
    ("04 // DESIGN & FRONTEND", ["React", "Next.js", "SVG / CSS Motion", "UI Architecture", "Real-Time Visuals"]),
]


def micro(kind: int, cx: float, cy: float, col: str) -> str:
    """6px-radius geometric glyph; the shape varies by row so each tile reads as its own mark."""
    k = kind % 5
    if k == 0:
        return f'<rect x="{cx - 4}" y="{cy - 4}" width="8" height="8" fill="none" stroke="{col}" stroke-width="1.5"/>'
    if k == 1:
        return f'<path d="M{cx},{cy - 5} L{cx + 5},{cy + 4} H{cx - 5} Z" fill="none" stroke="{col}" stroke-width="1.5" stroke-linejoin="round"/>'
    if k == 2:
        return f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="none" stroke="{col}" stroke-width="1.5"/>'
    if k == 3:
        return f'<path d="M{cx},{cy - 5} L{cx + 5},{cy} L{cx},{cy + 5} L{cx - 5},{cy} Z" fill="none" stroke="{col}" stroke-width="1.5" stroke-linejoin="round"/>'
    return f'<path d="M{cx - 5},{cy + 4} V{cy - 1} M{cx},{cy + 4} V{cy - 5} M{cx + 5},{cy + 4} V{cy + 1}" fill="none" stroke="{col}" stroke-width="1.5"/>'


def stack(theme: str) -> str:
    c = THEMES[theme]
    W, H, M, G = 900, 245, 16, 12
    cw, top, ph, row = 208, 16, 213, 28  # columns at x = 16, 236, 456, 676
    out = open_svg(W, H, "Languages and capabilities", c, [
        ".col{animation:spring .8s " + EASE22 + " both}",
        "@keyframes tsweep{0%{transform:translateX(0)}60%,100%{transform:translateX(440px)}}",
        ".tsw{animation:tsweep 6s ease-in-out infinite both}",
        *[f".col{i}{{animation-delay:{i * 90}ms}} .tsw{i}{{animation-delay:{i * 0.5}s}}" for i in range(4)],
    ])
    out += ["<defs>",
            f'<linearGradient id="tsh"><stop offset="0" stop-color="{c["key"]}" stop-opacity="0"/><stop offset="0.5" stop-color="{c["key"]}" stop-opacity=".16"/><stop offset="1" stop-color="{c["key"]}" stop-opacity="0"/></linearGradient>',
            *[f'<clipPath id="tc{i}"><rect x="1" y="1" width="{cw - 2}" height="{ph - 2}" rx="4"/></clipPath>' for i in range(4)],
            "</defs>"]
    for i, (head, items) in enumerate(STACK):
        x = M + i * (cw + G)
        # position on an outer group: the CSS animation owns `transform` on the inner one and would otherwise reset the translate
        out.append(f'<g transform="translate({x},{top})"><g class="col col{i}">')
        out.append(f'<rect x="0.5" y="0.5" width="{cw - 1}" height="{ph - 1}" rx="5" fill="{c["g1"]}" stroke="{c["line"]}" stroke-width="1"/>')
        out.append(f'<rect x="0" y="12" width="2" height="16" fill="{c["key"]}"/>')
        out.append(T(14, 25, [("k", head)], "m", 11))
        out.append(f'<line x1="14" y1="38" x2="{cw - 14}" y2="38" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>')
        for j, name in enumerate(items):
            cy = 56 + j * row
            out.append(micro(i + j, 22, cy, c["key"] if j % 3 == 0 else c["mute"]))
            out.append(T(38, cy + 4, [("n", name)], "m", 12))
        out.append(f'<g clip-path="url(#tc{i})"><g transform="skewX(-20)"><rect class="tsw tsw{i}" x="-120" y="0" width="70" height="{ph}" fill="url(#tsh)"/></g></g>')
        out.append("</g></g>")
    return close_svg(out)


# ---------- featured security card ----------

WEBGUARD = [("URL", "Capture"), ("Feature", "Extraction"), ("CNN-BiLSTM", "+ SVM + XGBoost"), ("Threat", "Verdict")]


def webguard(theme: str) -> str:
    c = THEMES[theme]
    W, H, M, PX0, PX1 = 900, 115, 24, 400, 836
    xs = [PX0 + (PX1 - PX0) * i / 3 for i in range(4)]
    begin, cycle, s0, e0, ny = 0.9, 4.0, 0.05, 0.95, 44
    node_css = [f".nn{i}{{animation:node {cycle}s linear {begin + s0 * cycle + (x - xs[0]) / (xs[-1] - xs[0]) * (e0 - s0) * cycle - 0.16:.2f}s infinite both}}"
                for i, x in enumerate(xs)]
    out = open_svg(W, H, "WebGuard: IEEE published, ICIET first prize in cybersecurity", c, [
        f".enter{{animation:spring .8s {EASE22} both}}",
        ".flow{stroke-dasharray:4 6;animation:flow10 2s linear infinite both}",
        ".bk{animation:radar 2.5s ease-out infinite both}",
        *node_css,
    ])
    out.append('<g class="enter">')
    out.append(T(M, 30, [("k", "IEEE PUBLISHED \u00b7 ICIET 1ST PRIZE")], "m", 12))
    out.append(f'<text x="{M}" y="64" class="sn nm">WebGuard</text>')
    out.append(T(M, 88, [("m2", "Hybrid ML phishing and malware detection.")], "m", 12))
    out.append(f'<circle cx="{W - 26}" cy="26" r="3.5" fill="{c["key"]}"/>')
    out.append(f'<circle class="o bk" cx="{W - 26}" cy="26" r="3.5" fill="none" stroke="{c["key"]}" stroke-width="1.5" opacity="0"/>')
    out.append(f'<line x1="{PX0 - 40}" y1="16" x2="{PX0 - 40}" y2="{H - 16}" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>')
    flow = f"M{xs[0]:.1f},{ny} H{xs[-1]:.1f}"
    out.append(f'<path d="{flow}" stroke="{c["dim"]}" stroke-width="1" fill="none"/>')
    out.append(f'<path class="flow" d="{flow}" stroke="{c["key"]}" stroke-width="1.5" fill="none"/>')
    for i, (x, labels) in enumerate(zip(xs, WEBGUARD)):
        out.append(f'<circle cx="{x:.1f}" cy="{ny}" r="4" fill="{c["bg"]}" stroke="{c["key"]}" stroke-width="1.5"/>')
        out.append(f'<circle class="o nn{i}" cx="{x:.1f}" cy="{ny}" r="7" fill="{c["key"]}" fill-opacity=".2" stroke="{c["key"]}" stroke-width="1" opacity="0"/>')
        for j, label in enumerate(labels):
            out.append(T(round(x, 1), 72 + j * 14, [("n" if j == 0 else "m2", label)], "m", 11, "middle"))
    out.append(pulse(c["key"], flow, cycle, begin, s0, e0))
    out.append("</g>")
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
        write(f"assets/stack-{theme}.svg", stack(theme))
        write(f"assets/proj-webguard-{theme}.svg", webguard(theme))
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
