"""Render the profile cards (dark and light) and refresh the README foundational table.

Standard library only. Reads live repository metadata from the GitHub API.
"""
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import escape

USER = "Kr0wd"
FLAGSHIP = {"Kr0wd", "OpsPilot", "AegisGraph", "ModelProof", "StreamForge"}

W, H, LEFT = 900, 380, 360
FS, CW = 13, 7.8  # font size and forced advance per monospace cell
PREFIX = 17       # "Key" + space + dots + space; every value starts at this column

THEMES = {
    "dark": dict(bg="#0d1117", line="#30363d", fg="#e6edf3", key="#58a6ff", dim="#484f58", mute="#8b949e", ok="#3fb950"),
    "light": dict(bg="#ffffff", line="#d0d7de", fg="#1f2328", key="#0969da", dim="#afb8c1", mute="#59636e", ok="#1a7f37"),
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

TOPOLOGY = [
    [("n", "[ StreamForge ]"), ("m", "  ingest, DLQ")],
    [("m", "       |")],
    [("m", "       v")],
    [("n", "[ AegisGraph  ]"), ("m", "  evidence, SSRF")],
    [("m", "       |")],
    [("m", "       v")],
    [("n", "[ OpsPilot    ]"), ("m", "  citation gate")],
    [("m", "       |")],
    [("m", "       v")],
    [("n", "[ ModelProof  ]"), ("m", "  spend cap, gate")],
]


def fetch_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USER}/repos?per_page=100"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": f"{USER}-profile-build"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def mono(x: float, y: float, parts: list[tuple[str, str]], cls: str = "m") -> str:
    """One text run; textLength pins every character to CW so columns cannot drift."""
    n = sum(len(t) for _, t in parts)
    spans = "".join(f'<tspan class="{c}">{escape(t)}</tspan>' for c, t in parts)
    return (f'<text x="{x}" y="{y}" xml:space="preserve" class="{cls}" '
            f'textLength="{n * CW:.1f}" lengthAdjust="spacing">{spans}</text>')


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


def render(theme: str, rows: list[tuple[str, str]]) -> str:
    c = THEMES[theme]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="kr0wd@systems profile card">',
        "<style>",
        f".m{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace;font-size:{FS}px}}",
        f".s{{font-family:'Inter','Segoe UI',Helvetica,Arial,sans-serif;font-size:13px;font-weight:600;fill:{c['fg']}}}",
        f".k{{fill:{c['key']};font-weight:700}} .d{{fill:{c['dim']}}} .v{{fill:{c['fg']}}}",
        f".h{{fill:{c['ok']};font-weight:700}} .n{{fill:{c['fg']}}} .m2{{fill:{c['mute']}}}",
        "@keyframes lineIn{from{opacity:0;transform:translateX(6px)}to{opacity:1;transform:translateX(0)}}",
        "@keyframes blink{0%,49.9%{opacity:1}50%,100%{opacity:0}}",
        "@keyframes pulse{0%,100%{stroke-opacity:.15}50%{stroke-opacity:.6}}",
        # "both" keeps a row hidden during its stagger delay, then holds the final state
        ".row{animation:lineIn .28s ease-out both}",
        *[f".row-{i}{{animation-delay:{i * 45}ms}}" for i in range(len(rows) + 2)],
        f".cur{{fill:{c['ok']};animation:blink 1s steps(2,start) infinite}}",
        f".ring{{fill:none;stroke:{c['key']};stroke-width:1;animation:pulse 4s ease-in-out infinite}}",
        "@media (prefers-reduced-motion:reduce){.row,.cur,.ring{animation:none}}",
        "</style>",
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="6" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1"/>',
        f'<line x1="{LEFT + 0.5}" y1="1" x2="{LEFT + 0.5}" y2="{H - 1}" stroke="{c["line"]}" stroke-width="1" shape-rendering="crispEdges"/>',
    ]

    cell, x0, y0, off = 10, 35, 40, 3
    layers = [(off, c["dim"]), (0, c["key"])]  # extruded shadow, then face
    out.append('<g shape-rendering="crispEdges">')
    for d, fill in layers:
        for i, ch in enumerate("KR0WD"):
            for r, bits in enumerate(GLYPHS[ch]):
                for m in re.finditer("1+", bits):
                    x = x0 + (i * 6 + m.start()) * cell + d
                    out.append(f'<rect x="{x}" y="{y0 + r * cell + d}" width="{len(m.group()) * cell}" height="{cell}" fill="{fill}"/>')
    out.append("</g>")
    out.append(f'<rect class="ring" x="{x0 - 12}" y="{y0 - 12}" width="{29 * cell + off + 24}" height="{7 * cell + off + 24}" rx="4"/>')
    out.append(f'<text x="{x0}" y="138" class="s">Rahul K J</text>')

    base, step = 172, 16
    for i, parts in enumerate(TOPOLOGY):
        out.append(mono(x0, base + i * step, [("m2" if t == "m" else "n", s) for t, s in parts]))

    # Signal dots ride the connector between consecutive boxes (box rows 0, 3, 6, 9).
    cx = x0 + 7 * CW + CW / 2
    for seg, color in enumerate((c["ok"], c["key"], c["ok"])):
        top, bot = base + 3 * seg * step + 4, base + 3 * (seg + 1) * step - 12
        out.append(
            f'<g opacity="0"><circle r="5" fill="{color}" fill-opacity=".25"/><circle r="2.5" fill="{color}"/>'
            f'<animateMotion dur="1.8s" begin="{seg * 0.6}s" repeatCount="indefinite" path="M{cx:.1f},{top} V{bot}"/>'
            f'<animate attributeName="opacity" dur="1.8s" begin="{seg * 0.6}s" repeatCount="indefinite" '
            f'values="0;1;1;0" keyTimes="0;0.15;0.85;1"/></g>')

    rx, y = LEFT + 24, 64
    out.append(mono(rx, y, [("h", "kr0wd@systems")], "m row row-0"))
    out.append(f'<text x="{rx + 13 * CW + 2:.1f}" y="{y}" class="m cur">▋</text>')
    out.append(mono(rx, y + 24, [("d", "-" * 13)], "m row row-1"))
    for i, (key, val) in enumerate(rows):
        dots = "." * (PREFIX - len(key) - 2)
        assert len(dots) >= 3, key
        out.append(mono(rx, y + 56 + i * 24, [("k", key), ("d", f" {dots} "), ("v", val)], f"m row row-{i + 2}"))
    out.append("</svg>")
    svg = "\n".join(out) + "\n"
    ET.fromstring(svg)  # fail the build on malformed XML
    return svg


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


def main() -> None:
    repos = fetch_repos()
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = spec_rows(repos, date)
    os.makedirs("assets", exist_ok=True)
    for theme in THEMES:
        with open(f"assets/card-{theme}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(render(theme, rows))

    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    block = f"<!-- FOUNDATIONAL:START -->\n{foundational_table(repos)}\n<!-- FOUNDATIONAL:END -->"
    readme, n = re.subn(r"<!-- FOUNDATIONAL:START -->.*?<!-- FOUNDATIONAL:END -->", lambda _: block, readme, flags=re.DOTALL)
    assert n == 1, "README foundational markers missing"
    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)


if __name__ == "__main__":
    main()
