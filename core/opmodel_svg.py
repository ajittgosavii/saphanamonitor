"""SVG of the Target Operating Model for AI-augmented HANA monitoring.

A layered capability stack: 24x7 telemetry -> always-on agentic layer ->
human-by-exception layer (L1/L1.5/L2) -> governance & assurance, with the
autonomous loop and the human escalation path drawn explicitly.
"""
from __future__ import annotations

INK = "#1d2d3e"
BLUE = "#0a6ed1"
TEAL = "#15c2c9"
AMBER = "#ed9b13"
GREEN = "#2e7d32"
GREY = "#5b6b7b"
NAVY = "#0b1f33"


def _band(x, y, w, h, fill, label, label_color="#ffffff"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" '
            f'opacity="0.12"/>'
            f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{fill}"/>'
            f'<text x="{x+18}" y="{y+24}" font-size="13" font-weight="800" '
            f'fill="{fill}">{label}</text>')


def _chip(x, y, w, h, title, sub, stroke):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#ffffff" '
            f'stroke="{stroke}" stroke-width="1.8"/>'
            f'<text x="{x+w/2}" y="{y+24}" font-size="12.5" font-weight="700" fill="{INK}" '
            f'text-anchor="middle">{title}</text>'
            f'<text x="{x+w/2}" y="{y+42}" font-size="10.5" fill="{GREY}" '
            f'text-anchor="middle">{sub}</text>')


def build_operating_model_svg() -> str:
    W, H = 1180, 640
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" '
        f'font-family="Segoe UI, Arial, sans-serif">',
        '<defs><marker id="om" markerWidth="9" markerHeight="9" refX="7" refY="3" '
        f'orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="{GREY}"/></marker></defs>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="22" y="32" font-size="20" font-weight="800" fill="{INK}">'
        'Target Operating Model — AI-Augmented HANA Monitoring</text>',
        f'<text x="22" y="54" font-size="12.5" fill="{GREY}">'
        'Agents own the 24×7 toil; humans own judgement &amp; governance</text>',
    ]

    # Band 1 — Telemetry
    s.append(_band(20, 74, 900, 70, BLUE, "TELEMETRY · 24×7×365"))
    srcs = ["Splunk", "HANA Cockpit", "BODS", "CMC / SAP BI", "SLT", "HVR", "tcVision", "SDI"]
    cw = 104
    for i, src in enumerate(srcs):
        s.append(_chip(150 + i * cw, 86, cw - 8, 46, src, "feed", BLUE))

    # Band 2 — Agentic layer (always-on)
    s.append(_band(20, 168, 900, 96, TEAL, "AGENTIC LAYER · always-on · no shift premium"))
    agent_chips = [
        ("Detect", "watch + RAG"), ("Triage", "Claude diagnoses"),
        ("Auto-remediate", "low-risk runbooks"), ("Report", "audit + notify"),
    ]
    aw = 210
    for i, (t, sub) in enumerate(agent_chips):
        s.append(_chip(150 + i * aw, 188, aw - 16, 60, t, sub, TEAL))

    # Band 3 — Human layer (by exception)
    s.append(_band(20, 288, 900, 110, AMBER, "HUMAN LAYER · by exception &amp; judgement"))
    human_chips = [
        ("L1 — oversight", "agent-assisted monitoring; fewer seats"),
        ("L1.5 — approve", "sign off medium-risk; known-error"),
        ("L2 — judgement", "RCA, change, complex incidents"),
    ]
    hw = 290
    for i, (t, sub) in enumerate(human_chips):
        s.append(_chip(150 + i * hw, 312, hw - 16, 66, t, sub, AMBER))

    # Band 4 — Governance & assurance
    s.append(_band(20, 422, 900, 96, NAVY, "GOVERNANCE &amp; ASSURANCE · human-owned"))
    gov_chips = [
        ("Policy & guardrails", "risk tiers, approvals"),
        ("Audit trail", "every action logged"),
        ("Agent performance", "accuracy, deflection, drift"),
        ("Security & compliance", "access, data, SoD"),
    ]
    gw = 215
    for i, (t, sub) in enumerate(gov_chips):
        s.append(_chip(150 + i * gw, 442, gw - 16, 58, t, sub, NAVY))

    # Vertical flow arrows (telemetry -> agentic -> governance)
    s.append(f'<line x1="90" y1="144" x2="90" y2="168" stroke="{GREY}" stroke-width="2" marker-end="url(#om)"/>')
    s.append(f'<line x1="90" y1="264" x2="90" y2="288" stroke="{GREY}" stroke-width="2" marker-end="url(#om)"/>')
    s.append(f'<line x1="90" y1="398" x2="90" y2="422" stroke="{GREY}" stroke-width="2" marker-end="url(#om)"/>')

    # Autonomous loop (agentic -> back to telemetry) on the right
    s.append(f'<path d="M 920 216 q 70 0 70 -60 q 0 -60 -70 -60" fill="none" '
             f'stroke="{TEAL}" stroke-width="2" stroke-dasharray="5 5" marker-end="url(#om)"/>')
    s.append(f'<text x="1000" y="150" font-size="10.5" fill="{TEAL}">autonomous</text>')
    s.append(f'<text x="1000" y="164" font-size="10.5" fill="{TEAL}">re-monitor loop</text>')

    # Escalation (agentic -> human) for medium/high risk
    s.append(f'<path d="M 920 240 q 130 0 130 50 q 0 40 -130 40" fill="none" '
             f'stroke="{AMBER}" stroke-width="2" marker-end="url(#om)"/>')
    s.append(f'<text x="1000" y="300" font-size="10.5" fill="{AMBER}">escalate</text>')
    s.append(f'<text x="1000" y="314" font-size="10.5" fill="{AMBER}">med/high risk</text>')

    # Human -> governance feedback
    s.append(f'<path d="M 920 360 q 150 0 150 60 q 0 30 -150 30" fill="none" '
             f'stroke="{NAVY}" stroke-width="1.8" stroke-dasharray="4 4" marker-end="url(#om)"/>')
    s.append(f'<text x="1000" y="420" font-size="10.5" fill="{NAVY}">tune policy</text>')

    # Footnote
    s.append(f'<text x="22" y="560" font-size="12" fill="{INK}" font-weight="700">'
             'Shift in ownership:</text>')
    s.append(f'<text x="22" y="582" font-size="11.5" fill="{GREY}">'
             '• Repetitive L1/L1.5 toil (monitoring, checklist, RAG, reporting, job re-runs, '
             'agent restarts) → agents, 24×7, no rota premium.</text>')
    s.append(f'<text x="22" y="602" font-size="11.5" fill="{GREY}">'
             '• Judgement, change approval, RCA, and governance → humans, smaller and '
             'higher-skill, freed from night-shift monitoring.</text>')
    s.append("</svg>")
    return "".join(s)
