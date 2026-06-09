"""SVG interaction diagrams for the agent resolution loop.

Two modes:
  build_flow_svg("hitl")        -> human approval gate in the loop
  build_flow_svg("autonomous")  -> policy auto-approve, high-risk escalates
"""
from __future__ import annotations

INK = "#1d2d3e"
BLUE = "#0a6ed1"
TEAL = "#15c2c9"
AMBER = "#ed9b13"
GREEN = "#2e7d32"
RED = "#c62828"
GREY = "#5b6b7b"


def _node(x, y, w, h, title, sub, stroke, fill="#ffffff"):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="2"/>'
        f'<text x="{x + w/2}" y="{y + 26}" font-size="14" font-weight="700" '
        f'fill="{INK}" text-anchor="middle">{title}</text>'
        f'<text x="{x + w/2}" y="{y + 46}" font-size="11" fill="{GREY}" '
        f'text-anchor="middle">{sub}</text>'
    )


def _arrow(x1, y1, x2, y2, color=GREY, label="", dashed=False, up=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    seg = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
           f'stroke-width="2"{dash} marker-end="url(#ar)"/>')
    if label:
        my = (y1 + y2) / 2 + (-8 if up else 16)
        seg += (f'<text x="{(x1+x2)/2}" y="{my}" font-size="10.5" fill="{color}" '
                f'text-anchor="middle">{label}</text>')
    return seg


def build_flow_svg(mode: str) -> str:
    hitl = mode == "hitl"
    W, H = 1180, 300
    gate_title = "👤 Human Approval" if hitl else "⚙️ Policy Gate"
    gate_sub = "operator approves" if hitl else "auto-approve low-risk"
    gate_color = AMBER if hitl else GREEN

    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" '
        f'font-family="Segoe UI, Arial, sans-serif">',
        '<defs><marker id="ar" markerWidth="9" markerHeight="9" refX="7" refY="3" '
        f'orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="{GREY}"/></marker></defs>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="20" y="30" font-size="16" font-weight="800" fill="{INK}">'
        + ("Human-in-the-Loop resolution" if hitl else "Autonomous resolution")
        + "</text>",
    ]

    y = 70
    nodes = [
        (20, "🔎 Detector", "breach + RAG", GREY),
        (210, "🧠 Triage Agent", "Claude diagnoses", BLUE),
        (400, gate_title, gate_sub, gate_color),
        (590, "🛠️ Executor", "runs runbook tool", TEAL),
        (780, "✅ Verifier", "re-checks KPI", GREEN),
        (970, "📝 Reporter", "audit + notify", GREY),
    ]
    nw = 170
    for x, title, sub, col in nodes:
        s.append(_node(x, y, nw, 64, title, sub, col))

    # forward arrows
    xs = [20, 210, 400, 590, 780, 970]
    for i in range(len(xs) - 1):
        s.append(_arrow(xs[i] + nw, y + 32, xs[i + 1], y + 32))

    # feedback loop Verifier -> Detector (re-monitor)
    s.append(f'<path d="M{780+nw/2} {y+64} q 0 70 -{ (780+nw/2)-(20+nw/2) } 70 '
             f'q -200 0 -200 -70" fill="none" stroke="{GREY}" stroke-width="1.6" '
             f'stroke-dasharray="5 5" marker-end="url(#ar)"/>')
    s.append(f'<text x="430" y="{y+150}" font-size="11" fill="{GREY}" '
             f'text-anchor="middle">continuous re-monitoring loop</text>')

    # gate-specific branch
    if hitl:
        s.append(_arrow(400 + nw / 2, y, 400 + nw / 2, y - 30, RED, "deny → revise", up=True))
        s.append(f'<text x="{400+nw/2}" y="{y-36}" font-size="10.5" fill="{RED}" '
                 f'text-anchor="middle">human can deny / edit before any change</text>')
    else:
        # high-risk escalation branch from gate
        s.append(_arrow(400 + nw / 2, y, 400 + nw / 2, y - 30, AMBER, "", up=True))
        s.append(f'<text x="{400+nw/2}" y="{y-36}" font-size="10.5" fill="{AMBER}" '
                 f'text-anchor="middle">high-risk → escalate to human</text>')

    s.append("</svg>")
    return "".join(s)
