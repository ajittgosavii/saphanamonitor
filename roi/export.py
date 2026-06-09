"""Business-case export — Excel workbook + PowerPoint deck for stakeholders.

Takes the computed 5-year TCO (and headline meta) and produces shareable
artifacts so the decision audience can circulate the numbers, not a screenshot.
"""
from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _money(x: float) -> str:
    return f"${x:,.0f}"


def _tco_chart_png(tco: dict) -> bytes:
    rows = tco["rows"]
    yrs = [r["year"] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=150)
    ax.plot(yrs, [r["cum_human"] for r in rows], "-o", color="#c62828", label="Human / FTE")
    ax.plot(yrs, [r["cum_ai"] for r in rows], "-o", color="#0a6ed1", label="Agentic AI")
    if tco.get("breakeven_year"):
        ax.axvline(tco["breakeven_year"], ls="--", color="#2e7d32", alpha=.7)
    ax.set_xlabel("Year"); ax.set_ylabel("Cumulative TCO ($)")
    ax.set_title("Cumulative 5-Year TCO — Human vs Agentic AI")
    ax.legend(); ax.grid(alpha=.25)
    ax.yaxis.set_major_formatter(lambda v, _: f"${v/1e6:.1f}M" if v >= 1e6 else f"${v/1e3:.0f}K")
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig)
    return buf.getvalue()


# ── Excel ────────────────────────────────────────────────────────────
def build_excel(meta: dict, tco: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.chart import LineChart, Reference
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    head_fill = PatternFill("solid", fgColor="0B1F33")
    head_font = Font(color="FFFFFF", bold=True)

    # Assumptions
    a = wb.active; a.title = "Assumptions"
    a["A1"] = "HANA Monitoring — Agentic AI Business Case"; a["A1"].font = Font(bold=True, size=14)
    items = [
        ("Region preset", meta.get("region")),
        ("Scenario", meta.get("scenario")),
        ("Concurrent seats", meta.get("total_seats")),
        ("FTE on payroll (24x7 rota)", meta.get("total_fte")),
        ("Shift premium (FTE/seat)", meta.get("shift_premium")),
        ("LLM token spend /yr (Y1)", meta.get("token_annual")),
        ("Infra + licensing /yr", meta.get("infra_annual")),
        ("AI governance / MLOps /yr", meta.get("governance_annual")),
        ("One-time build", meta.get("build_onetime")),
        ("Salary inflation /yr", meta.get("salary_inflation")),
        ("AI unit-cost decline /yr", meta.get("ai_cost_decline")),
        ("Year-1 adoption", meta.get("year1_adoption")),
    ]
    for i, (k, v) in enumerate(items, start=3):
        a[f"A{i}"] = k; a[f"B{i}"] = v
    a.column_dimensions["A"].width = 34; a.column_dimensions["B"].width = 22

    # Headline
    h = wb.create_sheet("Headline")
    head = [
        ("5-yr Human/FTE TCO", tco["tco_human"]),
        ("5-yr Agentic AI TCO", tco["tco_ai"]),
        ("5-yr net saving", tco["tco_saving"]),
        ("% saving", round(tco["pct_saving"] * 100, 1)),
        ("Breakeven year", tco.get("breakeven_year")),
    ]
    for i, (k, v) in enumerate(head, start=1):
        h[f"A{i}"] = k; h[f"B{i}"] = v
    h.column_dimensions["A"].width = 26; h.column_dimensions["B"].width = 18

    # 5Y TCO sheet + native line chart
    s = wb.create_sheet("5Y TCO")
    cols = ["Year", "Human/FTE", "AI residual labour", "AI tokens", "AI infra",
            "AI governance", "AI build", "Agentic AI total", "Annual saving",
            "Cum. Human", "Cum. AI", "Cum. saving"]
    s.append(cols)
    for c in range(1, len(cols) + 1):
        cell = s.cell(row=1, column=c); cell.fill = head_fill; cell.font = head_font
    for r in tco["rows"]:
        s.append([r["year"], r["human_only"], r["ai_residual_labour"], r["ai_tokens"],
                  r["ai_infra"], r["ai_governance"], r["ai_build"], r["ai_total"],
                  r["annual_saving"], r["cum_human"], r["cum_ai"], r["cum_saving"]])
    n = len(tco["rows"])
    chart = LineChart(); chart.title = "Cumulative TCO — Human vs Agentic AI"
    chart.y_axis.title = "Cumulative $"; chart.x_axis.title = "Year"
    data = Reference(s, min_col=10, max_col=11, min_row=1, max_row=1 + n)
    cats = Reference(s, min_col=1, min_row=2, max_row=1 + n)
    chart.add_data(data, titles_from_data=True); chart.set_categories(cats)
    chart.height, chart.width = 9, 17
    s.add_chart(chart, "N2")
    for col in "ABCDEFGHIJKL":
        s.column_dimensions[col].width = 15

    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()


# ── PowerPoint ───────────────────────────────────────────────────────
def build_pptx(meta: dict, tco: dict) -> bytes:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
    NAVY = RGBColor(0x0B, 0x1F, 0x33); BLUE = RGBColor(0x0A, 0x6E, 0xD1)
    GREEN = RGBColor(0x12, 0x8A, 0x4E)

    # Slide 1 — title
    s = prs.slides.add_slide(prs.slide_layouts[6])
    box = s.shapes.add_textbox(Inches(0.8), Inches(2.2), Inches(11.7), Inches(3))
    tf = box.text_frame; tf.word_wrap = True
    tf.text = "Agentic AI for SAP HANA Monitoring"
    tf.paragraphs[0].font.size = Pt(40); tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = NAVY
    p = tf.add_paragraph(); p.text = "5-Year Total Cost of Ownership — Business Case"
    p.font.size = Pt(22); p.font.color.rgb = BLUE
    p = tf.add_paragraph()
    p.text = f"{meta.get('region')} · scenario: {meta.get('scenario')}"
    p.font.size = Pt(14); p.font.color.rgb = RGBColor(0x5b, 0x6b, 0x7b)

    # Slide 2 — recommendation + headline metrics
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(0.9)).text_frame
    t.text = "Recommendation"
    t.paragraphs[0].font.size = Pt(30); t.paragraphs[0].font.bold = True
    t.paragraphs[0].font.color.rgb = NAVY
    rec = s.shapes.add_textbox(Inches(0.6), Inches(1.3), Inches(12.1), Inches(1.6)).text_frame
    rec.word_wrap = True
    win = tco["tco_saving"] > 0
    rec.text = (
        f"Agentic AI delivers the lower 5-year TCO ({_money(tco['tco_ai'])} vs "
        f"{_money(tco['tco_human'])} all-human) — {tco['pct_saving']*100:.0f}% lower, "
        f"{_money(tco['tco_saving'])} saved, breakeven Year {tco.get('breakeven_year')}. "
        f"The driver is the 24x7x365 rota: ~{meta.get('shift_premium')} FTE per seat for "
        f"round-the-clock cover vs an always-on agent with no shift premium."
        if win else
        "Under current assumptions the all-human model is cheaper — adjust deflection or AI cost inputs."
    )
    rec.paragraphs[0].font.size = Pt(16)
    rec.paragraphs[0].font.color.rgb = GREEN if win else RGBColor(0xc6, 0x28, 0x28)

    metrics = [
        ("Human 5-yr TCO", _money(tco["tco_human"])),
        ("Agentic AI 5-yr TCO", _money(tco["tco_ai"])),
        ("5-yr saving", _money(tco["tco_saving"])),
        ("% lower", f"{tco['pct_saving']*100:.0f}%"),
    ]
    x = Inches(0.6)
    for label, val in metrics:
        card = s.shapes.add_textbox(x, Inches(3.2), Inches(2.9), Inches(1.4)).text_frame
        card.text = val
        card.paragraphs[0].font.size = Pt(26); card.paragraphs[0].font.bold = True
        card.paragraphs[0].font.color.rgb = BLUE
        pp = card.add_paragraph(); pp.text = label
        pp.font.size = Pt(12); pp.font.color.rgb = RGBColor(0x5b, 0x6b, 0x7b)
        x = Inches(x.inches + 3.05)

    # chart image
    img = io.BytesIO(_tco_chart_png(tco))
    s.shapes.add_picture(img, Inches(0.6), Inches(4.8), width=Inches(8.0))

    # Slide 3 — table
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(0.8)).text_frame
    t.text = "Year-by-year TCO"
    t.paragraphs[0].font.size = Pt(28); t.paragraphs[0].font.bold = True
    t.paragraphs[0].font.color.rgb = NAVY
    rows = tco["rows"]
    table = s.shapes.add_table(len(rows) + 1, 5, Inches(0.6), Inches(1.4),
                               Inches(12.1), Inches(0.4 * (len(rows) + 1))).table
    for j, htxt in enumerate(["Year", "Human/FTE", "Agentic AI", "Saving", "Cum. saving"]):
        c = table.cell(0, j); c.text = htxt
        c.text_frame.paragraphs[0].font.bold = True; c.text_frame.paragraphs[0].font.size = Pt(12)
    for i, r in enumerate(rows, start=1):
        vals = [str(r["year"]), _money(r["human_only"]), _money(r["ai_total"]),
                _money(r["annual_saving"]), _money(r["cum_saving"])]
        for j, v in enumerate(vals):
            cell = table.cell(i, j); cell.text = v
            cell.text_frame.paragraphs[0].font.size = Pt(11)

    buf = io.BytesIO(); prs.save(buf)
    return buf.getvalue()
