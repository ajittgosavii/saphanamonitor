"""Hand-built SVG of the solution architecture, mirroring the source diagram.

Kept as a pure string builder so the Architecture page can both render it inline
and offer it as a downloadable .svg.
"""
from __future__ import annotations

BLUE = "#0a6ed1"
INK = "#1d2d3e"
AMBER = "#ed9b13"
GREEN = "#2e7d32"
GREY = "#5b6b7b"
PANEL = "#f2f5f9"


def _box(x, y, w, h, title, lines, fill="#ffffff", stroke=BLUE, title_fill=None):
    title_fill = title_fill or stroke
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" ry="10" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>',
        f'<text x="{x + 12}" y="{y + 24}" font-size="15" font-weight="700" '
        f'fill="{title_fill}">{title}</text>',
    ]
    ty = y + 46
    for ln in lines:
        parts.append(
            f'<text x="{x + 12}" y="{ty}" font-size="12.5" fill="{INK}">{ln}</text>'
        )
        ty += 19
    return "".join(parts)


def _arrow(x1, y1, x2, y2, label="", color=GREY, dashed=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    seg = (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="2"{dash} marker-end="url(#arrow)"/>'
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 6
        seg += (
            f'<text x="{mx}" y="{my}" font-size="11" fill="{color}" '
            f'text-anchor="middle">{label}</text>'
        )
    return seg


def build_svg() -> str:
    W, H = 1180, 760
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="100%" font-family="Segoe UI, Arial, sans-serif">',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" '
        'orient="auto" markerUnits="strokeWidth">'
        f'<path d="M0,0 L8,3 L0,6 z" fill="{GREY}"/></marker></defs>',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="24" y="34" font-size="22" font-weight="800" fill="{INK}">'
        'AI-Infused Automation for Proactive HANA Monitoring</text>',
        f'<text x="24" y="56" font-size="13" fill="{GREY}">'
        'Solution architecture — Claude (reasoning) + OpenAI (embeddings) · Streamlit prototype</text>',
    ]

    # 1) Input sources
    s.append(_box(
        24, 80, 230, 300, "INPUT SOURCES",
        ["• Splunk", "• HANA Cockpit", "• BODS Console",
         "• CMC Console (SAP BI)", "• SLT", "• HVR", "• tcVision", "• SDI"],
        fill=PANEL, stroke=GREY, title_fill=INK,
    ))
    s.append(f'<text x="30" y="368" font-size="11" fill="{GREY}">→ synthetic KPI feed</text>')

    # 2) Extraction / orchestration
    s.append(_box(
        290, 80, 250, 140, "EXTRACTION / ORCHESTRATION",
        ["Power Automate / BODS engine", "Techniques: Scripts · PDFs (AI",
         "Builder) · RPA", "Pull KPIs every 60 min"],
        stroke=AMBER, title_fill=AMBER,
    ))
    # 3) Process
    s.append(_box(
        290, 240, 250, 140, "PROCESS",
        ["1. Consolidate KPI data", "2. Compare vs thresholds",
         "3. Assign RAG status", "4. Generate report"],
        stroke=AMBER, title_fill=AMBER,
    ))

    # 4) Storage
    s.append(_box(
        580, 80, 250, 140, "STORAGE (SharePoint)",
        ["Library: Data Archive,", "CSV dump, Consolidated KPI",
         "Resultant (one sheet +", "thresholds) · team comments"],
        stroke=GREEN, title_fill=GREEN,
    ))
    # 5) Power BI
    s.append(_box(
        580, 240, 250, 140, "POWER BI VIEW",
        ["Consolidated KPI dataset", "RAG dashboards by category",
         "& source", "→ Monitoring Dashboard page"],
        stroke=BLUE,
    ))

    # 6) Copilot agent (the AI core)
    s.append(_box(
        870, 80, 286, 200, "COPILOT AGENT (AI core)",
        ["Claude  claude-opus-4-8 — reasoning:", "• Chat for insights (RAG-grounded)",
         "• Trend analysis 3 / 7 / 30 / 90d", "• SME stakeholder reports",
         "OpenAI  text-embedding-3-small:", "• Embeds KPI report → vector store",
         "→ Copilot Agent page"],
        stroke=BLUE, fill="#eef6ff",
    ))

    # 7) Monitoring team
    s.append(_box(
        870, 300, 286, 110, "MONITORING TEAM",
        ["Review reports · add KPI comments", "Approve agent actions · escalate to L2",
         "Trigger stakeholder email flow"],
        stroke=GREY, title_fill=INK,
    ))

    # 8) Stakeholder email
    s.append(_box(
        580, 430, 250, 110, "STAKEHOLDER EMAIL",
        ["HANA Checklist Report", "sent to stakeholders",
         "→ HANA Checklist Report page"],
        stroke=GREEN, title_fill=GREEN,
    ))

    # 9) ROI (the business case)
    s.append(_box(
        870, 430, 286, 110, "AGENTIC ROI",
        ["AI vs L1 / L1.5 / L2 effort", "Deflection · payback · FTE saved",
         "→ Agentic ROI page"],
        stroke=AMBER, title_fill=AMBER,
    ))

    # Arrows
    s.append(_arrow(254, 150, 290, 150, "Extract KPIs"))
    s.append(_arrow(415, 220, 415, 240))                       # extraction -> process
    s.append(_arrow(540, 300, 580, 300, "Store KPIs"))         # process -> storage(power bi area)
    s.append(_arrow(540, 150, 580, 150))                       # extraction -> storage
    s.append(_arrow(705, 220, 705, 240, "Fetch KPIs"))         # storage -> power bi
    s.append(_arrow(830, 150, 870, 150, "Train / ground"))     # storage -> copilot
    s.append(_arrow(830, 300, 870, 330, "Fetch KPIs"))         # power bi -> team? keep simple
    s.append(_arrow(1013, 280, 1013, 300, "Insights"))         # copilot -> team
    s.append(_arrow(870, 360, 830, 470, "Trigger email", dashed=True))  # team -> email
    s.append(_arrow(1013, 410, 1013, 430, "Business case"))    # team/copilot -> ROI

    s.append("</svg>")
    return "".join(s)
