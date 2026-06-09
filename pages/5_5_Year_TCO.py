"""5-Year TCO — AI Agents (tokens + infra + build + governance) vs Human/FTE."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.app_state import sidebar
from core.ui import top_header
from roi.roi_model import (
    DEFAULT_DEFLECTION,
    DEFAULT_SEATS,
    DEFAULT_SHIFT_FACTOR,
    REGION_PRESETS,
    TierInput,
    compute_tco,
    estimate_annual_token_cost,
)

st.set_page_config(page_title="5-Year TCO", page_icon="📐", layout="wide")

sidebar()
top_header("5-Year Total Cost of Ownership",
           "AI Agents (tokens + infrastructure + build + governance) vs Human / FTE",
           pill="📐 Decision view")


def money(x: float) -> str:
    return f"${x:,.0f}"


# ── Inputs ───────────────────────────────────────────────────────────
with st.sidebar:
    st.divider()
    st.subheader("TCO assumptions")
    region = st.selectbox("Cost preset (fully-loaded /FTE)", list(REGION_PRESETS))
    salary_infl = st.slider("Salary inflation /yr", 0.0, 0.12, 0.05, 0.01)
    ai_decline = st.slider("AI unit-cost decline /yr", 0.0, 0.30, 0.15, 0.05,
                           help="Token + infra costs typically fall year over year.")
    year1_adoption = st.slider("Year-1 automation adoption", 0.2, 1.0, 0.6, 0.05)

preset = REGION_PRESETS[region]

st.markdown("#### 1 · Human monitoring team (24×7)")
tiers: list[TierInput] = []
cols = st.columns(3)
for col, tier in zip(cols, ("L1", "L1.5", "L2")):
    with col:
        st.markdown(f"**{tier}**")
        seats = st.number_input(f"{tier} seats", 0.0, 50.0, float(DEFAULT_SEATS[tier]), 1.0,
                                key=f"t_seats_{tier}")
        cost = st.number_input(f"{tier} $/FTE", 0, 500_000, int(preset[tier]), 1000,
                               key=f"t_cost_{tier}_{region}")
        defl = st.slider(f"{tier} AI deflection", 0.0, 0.95, DEFAULT_DEFLECTION[tier], 0.05,
                         key=f"t_defl_{tier}")
        tiers.append(TierInput(tier, seats, cost, DEFAULT_SHIFT_FACTOR[tier], defl))

st.markdown("#### 2 · Agentic AI cost stack")
a1, a2, a3, a4 = st.columns(4)
with a1:
    interactions = st.number_input("Agent interactions / day", 10, 5000, 400, 10)
    in_tok = st.number_input("Avg input tokens", 200, 50_000, 4000, 100)
    out_tok = st.number_input("Avg output tokens", 100, 20_000, 800, 100)
with a2:
    caching = st.checkbox("60% token saving (caching + tiering)", True)
    token_cost = estimate_annual_token_cost(interactions, in_tok, out_tok) * (0.4 if caching else 1.0)
    st.metric("LLM tokens /yr (Y1)", money(token_cost))
with a3:
    infra = st.number_input("Infra + platform + licensing /yr", 0, 2_000_000, 60_000, 5_000)
    governance = st.number_input("AI governance / MLOps /yr", 0, 1_000_000, 45_000, 5_000,
                                 help="Prompt-eng, model monitoring, guardrails, audit.")
with a4:
    build = st.number_input("One-time build / integration", 0, 3_000_000, 120_000, 10_000)

tco = compute_tco(
    tiers=tiers, ai_token_annual=token_cost, ai_infra_annual=infra,
    ai_build_onetime=build, ai_governance_annual=governance,
    year1_adoption=year1_adoption, years=5,
    salary_inflation=salary_infl, ai_cost_decline=ai_decline,
)
rows = pd.DataFrame(tco["rows"])

# ── Headline ─────────────────────────────────────────────────────────
st.divider()
st.markdown("#### 3 · 5-year verdict")
m1, m2, m3, m4 = st.columns(4)
m1.metric("5-yr Human/FTE TCO", money(tco["tco_human"]))
m2.metric("5-yr Agentic AI TCO", money(tco["tco_ai"]))
m3.metric("5-yr net saving", money(tco["tco_saving"]),
          delta=f"{tco['pct_saving']*100:.0f}% lower")
m4.metric("Breakeven", f"Year {tco['breakeven_year']}" if tco["breakeven_year"] else "—")

total_seats = sum(t.seats for t in tiers)
total_fte = sum(t.fte for t in tiers)
shift_premium = (total_fte / total_seats) if total_seats else 0.0

if tco["tco_saving"] > 0:
    winner_html = f"""
<div style="border-radius:18px;padding:18px 22px;margin:6px 0 4px;color:#fff;
  background:linear-gradient(120deg,#0b5d2e 0%, #128a4e 55%, #15c2c9 140%);
  box-shadow:0 14px 36px rgba(11,93,46,.30);">
  <div style="font-size:.8rem;letter-spacing:.12em;opacity:.85;">RECOMMENDATION</div>
  <div style="font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:1.5rem;
    margin:2px 0 6px;">✅ Agentic AI wins the 5-year TCO — {tco['pct_saving']*100:.0f}% lower</div>
  <div style="font-size:.97rem;line-height:1.5;">
   The decisive factor is your <b>24×7×365 rotational shift</b>: covering one seat around
   the clock needs ≈ <b>{shift_premium:.1f} FTE</b> (3 shifts + weekends + leave + training).
   Your desk runs <b>{total_seats:.0f} seat(s) = {total_fte:.0f} people on payroll</b>.
   An AI agent is on duty <b>24×7×365 with no shift multiplier, no attrition, no ramp-up</b> —
   it absorbs the repetitive L1/L1.5 toil continuously. Net: <b>{money(tco['tco_ai'])}</b>
   (AI, all-in) vs <b>{money(tco['tco_human'])}</b> (all-human) over 5 years —
   <b>{money(tco['tco_saving'])} saved</b>, breaking even in <b>Year {tco['breakeven_year']}</b>.
  </div>
</div>
"""
    st.markdown(winner_html, unsafe_allow_html=True)
else:
    st.warning(
        "Under these assumptions the all-human model is cheaper — raise deflection or "
        "lower AI cost inputs to find the crossover. Note the all-human rota still carries "
        f"a {shift_premium:.1f}× shift premium ({total_fte:.0f} FTE for {total_seats:.0f} "
        "seat(s)) to sustain 24×7×365 coverage."
    )

# ── Graphs ───────────────────────────────────────────────────────────
g1, g2 = st.columns(2)
with g1:
    st.markdown("**Annual TCO — Human vs Agentic AI**")
    comp = rows.melt(id_vars="year", value_vars=["human_only", "ai_total"],
                     var_name="Model", value_name="Cost")
    comp["Model"] = comp["Model"].map({"human_only": "Human / FTE", "ai_total": "Agentic AI"})
    fig = px.bar(comp, x="year", y="Cost", color="Model", barmode="group",
                 color_discrete_map={"Human / FTE": "#c62828", "Agentic AI": "#0a6ed1"})
    fig.update_layout(height=360, yaxis_title="$/yr", xaxis_title="Year",
                      legend_title_text="", margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)

with g2:
    st.markdown("**Cumulative TCO (crossover)**")
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=rows["year"], y=rows["cum_human"], mode="lines+markers",
                              name="Human / FTE", line=dict(color="#c62828", width=3)))
    fig2.add_trace(go.Scatter(x=rows["year"], y=rows["cum_ai"], mode="lines+markers",
                              name="Agentic AI", line=dict(color="#0a6ed1", width=3)))
    if tco["breakeven_year"]:
        fig2.add_vline(x=tco["breakeven_year"], line_dash="dash", line_color="#2e7d32",
                       annotation_text=f"Breakeven Y{tco['breakeven_year']}")
    fig2.update_layout(height=360, yaxis_title="Cumulative $", xaxis_title="Year",
                       legend_title_text="", margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("**Agentic AI cost composition by year** (where the money goes)")
comp_cols = ["ai_residual_labour", "ai_tokens", "ai_infra", "ai_governance", "ai_build"]
labels = {"ai_residual_labour": "Residual humans", "ai_tokens": "LLM tokens",
          "ai_infra": "Infra / licensing", "ai_governance": "Governance / MLOps",
          "ai_build": "One-time build"}
stack = rows.melt(id_vars="year", value_vars=comp_cols, var_name="Component", value_name="Cost")
stack["Component"] = stack["Component"].map(labels)
fig3 = px.bar(stack, x="year", y="Cost", color="Component", barmode="stack")
fig3.update_layout(height=340, yaxis_title="$/yr", xaxis_title="Year",
                   legend_title_text="", margin=dict(l=0, r=0, t=10, b=0))
st.plotly_chart(fig3, use_container_width=True)

# ── Table ────────────────────────────────────────────────────────────
st.markdown("#### 4 · Year-by-year comparison table")
disp = rows.copy()
disp = disp.rename(columns={
    "year": "Year", "human_only": "Human/FTE TCO", "ai_total": "Agentic AI TCO",
    "annual_saving": "Annual saving", "cum_human": "Cum. Human",
    "cum_ai": "Cum. AI", "cum_saving": "Cum. saving",
})
show_cols = ["Year", "Human/FTE TCO", "Agentic AI TCO", "Annual saving",
             "Cum. Human", "Cum. AI", "Cum. saving"]
for c in show_cols[1:]:
    disp[c] = disp[c].map(money)
st.dataframe(disp[show_cols], hide_index=True, use_container_width=True)

total_row = pd.DataFrame([{
    "Year": "5-yr TOTAL", "Human/FTE TCO": money(tco["tco_human"]),
    "Agentic AI TCO": money(tco["tco_ai"]), "Annual saving": money(tco["tco_saving"]),
    "Cum. Human": money(tco["tco_human"]), "Cum. AI": money(tco["tco_ai"]),
    "Cum. saving": money(tco["tco_saving"]),
}])
st.dataframe(total_row, hide_index=True, use_container_width=True)

st.divider()
st.markdown("#### 5 · Export the business case")
meta = {
    "region": region, "scenario": st.session_state.get("scenario", "—"),
    "total_seats": total_seats, "total_fte": round(total_fte, 1),
    "shift_premium": round(shift_premium, 1),
    "token_annual": round(token_cost), "infra_annual": infra,
    "governance_annual": governance, "build_onetime": build,
    "salary_inflation": salary_infl, "ai_cost_decline": ai_decline,
    "year1_adoption": year1_adoption,
}
ex1, ex2 = st.columns(2)
try:
    from roi.export import build_excel, build_pptx

    ex1.download_button("⬇️ Excel workbook (.xlsx)", build_excel(meta, tco),
                        file_name="hana_agentic_business_case.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True)
    ex2.download_button("⬇️ PowerPoint deck (.pptx)", build_pptx(meta, tco),
                        file_name="hana_agentic_business_case.pptx",
                        mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                        use_container_width=True)
except Exception as e:
    st.warning(f"Export libraries unavailable ({e}). "
               "Install openpyxl + python-pptx + matplotlib.")

st.divider()
st.markdown(
    """
**How to read this for the decision**
- The AI line carries its **full cost stack** — LLM tokens, infrastructure/licensing,
  governance/MLOps oversight, and the one-time build — not just the model spend.
- Human cost **inflates** each year; AI **unit cost declines** as tokens get cheaper and
  caching/model-tiering matures — so the gap widens over the 5-year horizon.
- Most enterprises land on a **hybrid**: agents absorb high-volume L1/L1.5 toil 24×7,
  humans keep judgement-heavy L2 + governance. That's exactly what the residual-humans
  band in the stacked chart represents — AI augments, it doesn't fully replace.
    """
)
st.caption("Illustrative and fully parameterised — tune every input to your engagement. "
           "Token estimate uses claude-opus-4-8 list pricing; production blends prompt "
           "caching and a cheaper model tier for routine classification.")
