"""Agentic AI ROI — automation vs L1 / L1.5 / L2 human effort."""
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
    ROIInputs,
    TierInput,
    compute_roi,
    estimate_annual_token_cost,
)

st.set_page_config(page_title="Agentic ROI", page_icon="💰", layout="wide")

sidebar()

top_header("Agentic AI ROI — vs L1 / L1.5 / L2 effort",
           "Business case for the HANA monitoring copilot · every assumption is editable",
           pill="💰 Business case")


def money(x: float) -> str:
    return f"${x:,.0f}"


# ── Inputs ───────────────────────────────────────────────────────────
with st.sidebar:
    st.divider()
    st.subheader("ROI assumptions")
    region = st.selectbox("Cost preset (fully-loaded /FTE)", list(REGION_PRESETS))
    horizon = st.slider("Horizon (years)", 1, 5, 3)
    year1_adoption = st.slider("Year-1 adoption of steady-state automation", 0.2, 1.0, 0.6, 0.05)

preset = REGION_PRESETS[region]

st.subheader("1 · Human monitoring team (24×7 desk)")
st.caption("Seats = concurrent people on the rota. FTE multiplier covers shifts, "
           "weekends, leave & training for round-the-clock coverage.")

tiers: list[TierInput] = []
header = st.columns([1.1, 1, 1.3, 1.2, 1.4])
for col, label in zip(header, ["Tier", "Seats", "FTE / seat", "Loaded $/FTE", "AI deflection"]):
    col.markdown(f"**{label}**")

for tier in ("L1", "L1.5", "L2"):
    c0, c1, c2, c3, c4 = st.columns([1.1, 1, 1.3, 1.2, 1.4])
    c0.markdown(f"**{tier}**")
    seats = c1.number_input("seats", 0.0, 50.0, float(DEFAULT_SEATS[tier]), 1.0,
                            key=f"seats_{tier}", label_visibility="collapsed")
    shift = c2.number_input("shift", 1.0, 7.0, DEFAULT_SHIFT_FACTOR[tier], 0.1,
                            key=f"shift_{tier}", label_visibility="collapsed")
    cost = c3.number_input("cost", 0, 500_000, int(preset[tier]), 1000,
                           key=f"cost_{tier}_{region}", label_visibility="collapsed")
    defl = c4.slider("defl", 0.0, 0.95, DEFAULT_DEFLECTION[tier], 0.05,
                     key=f"defl_{tier}", label_visibility="collapsed")
    tiers.append(TierInput(name=tier, seats=seats, loaded_cost=cost,
                           shift_factor=shift, deflection=defl))

st.subheader("2 · Agentic AI platform cost")
ac1, ac2, ac3 = st.columns(3)
with ac1:
    st.markdown("**LLM token spend (estimator)**")
    interactions = st.number_input("Agent interactions / day", 10, 5000, 400, 10)
    in_tok = st.number_input("Avg input tokens / interaction", 200, 50_000, 4000, 100)
    out_tok = st.number_input("Avg output tokens / interaction", 100, 20_000, 800, 100)
    token_cost = estimate_annual_token_cost(interactions, in_tok, out_tok)
    st.caption(f"≈ {money(token_cost)} / yr at list price "
               "(prompt caching + a Haiku/Sonnet tier cut this substantially)")
with ac2:
    platform_infra = st.number_input("Platform + infra + licensing /yr", 0, 2_000_000,
                                     60_000, 5_000)
    apply_caching = st.checkbox("Assume 60% token saving (caching + model tiering)", True)
with ac3:
    build_onetime = st.number_input("One-time build / integration", 0, 3_000_000,
                                    120_000, 10_000)

effective_token = token_cost * (0.4 if apply_caching else 1.0)
ai_platform_annual = effective_token + platform_infra

inp = ROIInputs(
    tiers=tiers,
    ai_platform_annual=ai_platform_annual,
    ai_build_onetime=build_onetime,
    year1_adoption=year1_adoption,
    horizon_years=horizon,
)
r = compute_roi(inp)

# ── Headline results ─────────────────────────────────────────────────
st.divider()
st.subheader("3 · Results")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Baseline labour /yr", money(r["baseline_annual"]))
m2.metric("Net savings /yr", money(r["net_annual_savings"]),
          delta=f"{r['pct_reduction']*100:.0f}% lower")
m3.metric("FTE reduced", f"{r['fte_reduced']:.1f}", help="Headcount-equivalent automated")
m4.metric("Payback",
          f"{r['payback_months']:.1f} mo" if r["payback_months"] else "n/a")

m5, m6, m7, m8 = st.columns(4)
m5.metric("Residual labour /yr", money(r["residual_annual"]))
m6.metric("AI platform /yr", money(r["ai_platform_annual"]))
m7.metric(f"{horizon}-yr net benefit", money(r["net_benefit_horizon"]))
m8.metric(f"{horizon}-yr ROI", f"{r['roi_pct']:.0f}%")

st.divider()
g1, g2 = st.columns(2)

with g1:
    st.markdown("**Annual cost: today vs agentic model**")
    comp = pd.DataFrame(
        {
            "Model": ["Human-only (today)", "Agentic AI model"],
            "Residual labour": [r["baseline_annual"], r["residual_annual"]],
            "AI platform": [0, r["ai_platform_annual"]],
        }
    )
    melt = comp.melt(id_vars="Model", var_name="Component", value_name="Cost")
    fig = px.bar(melt, x="Model", y="Cost", color="Component",
                 color_discrete_map={"Residual labour": "#0a6ed1", "AI platform": "#ed9b13"})
    fig.update_layout(height=380, legend_title_text="", yaxis_title="$/yr",
                      margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)

with g2:
    st.markdown("**Cumulative net cash flow**")
    cf = pd.DataFrame(r["cashflow"])
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=cf["year"], y=cf["cumulative_net"], mode="lines+markers",
                              line=dict(color="#2e7d32", width=3), name="Cumulative net"))
    fig2.add_hline(y=0, line_dash="dash", line_color="#888")
    fig2.update_layout(height=380, xaxis_title="Year", yaxis_title="Cumulative $ (net of build)",
                       margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("**Per-tier breakdown**")
pt = pd.DataFrame(r["per_tier"])
pt["deflection"] = (pt["deflection"] * 100).round(0).astype(int).astype(str) + "%"
pt = pt.rename(columns={
    "name": "Tier", "fte": "FTE", "baseline_cost": "Baseline $/yr",
    "residual_cost": "Residual $/yr", "fte_reduced": "FTE automated",
    "deflection": "Deflection",
})
pt["Baseline $/yr"] = pt["Baseline $/yr"].map(money)
pt["Residual $/yr"] = pt["Residual $/yr"].map(money)
pt["FTE"] = pt["FTE"].round(1)
pt["FTE automated"] = pt["FTE automated"].round(1)
st.dataframe(pt, hide_index=True, use_container_width=True)

st.divider()
st.subheader("Sensitivity — what moves the business case")
swing = st.slider("Vary each driver by ±", 0.05, 0.50, 0.20, 0.05,
                  format="%.0f%%", key="sens_swing")


def _inputs(loaded=1.0, defl=1.0, shift=1.0, plat=1.0, build_m=1.0, adopt=1.0) -> ROIInputs:
    ts = [TierInput(t.name, t.seats, t.loaded_cost * loaded, t.shift_factor * shift,
                    min(0.95, t.deflection * defl)) for t in tiers]
    return ROIInputs(ts, inp.ai_platform_annual * plat, inp.ai_build_onetime * build_m,
                     min(1.0, inp.year1_adoption * adopt), inp.horizon_years)


base_net = compute_roi(_inputs())["net_annual_savings"]
levers = [
    ("Labour cost / FTE", "loaded"),
    ("AI deflection rate", "defl"),
    ("24×7 shift factor", "shift"),
    ("AI platform $/yr", "plat"),
    ("One-time build", "build_m"),
    ("Year-1 adoption", "adopt"),
]
rows_s = []
for label, kw in levers:
    lo = compute_roi(_inputs(**{kw: 1 - swing}))["net_annual_savings"]
    hi = compute_roi(_inputs(**{kw: 1 + swing}))["net_annual_savings"]
    rows_s.append({"lever": label, "lo": min(lo, hi), "hi": max(lo, hi),
                   "swing": abs(hi - lo)})
rows_s.sort(key=lambda x: x["swing"])

fig_t = go.Figure()
for r in rows_s:
    fig_t.add_trace(go.Bar(
        y=[r["lever"]], x=[r["hi"] - r["lo"]], base=r["lo"], orientation="h",
        marker_color="#0a6ed1", showlegend=False,
        hovertemplate=f"{r['lever']}<br>net savings: %{{base:$,.0f}} → "
                      f"{money(r['hi'])}<extra></extra>"))
fig_t.add_vline(x=base_net, line_dash="dash", line_color="#c62828",
                annotation_text=f"base {money(base_net)}")
fig_t.update_layout(height=320, xaxis_title="Net annual savings ($)", yaxis_title="",
                    margin=dict(l=0, r=0, t=10, b=0))
st.plotly_chart(fig_t, use_container_width=True)
st.caption(f"Each bar spans net annual savings when that single driver moves ±{swing*100:.0f}% "
           "(all else held). Longest bar = the assumption your business case is most sensitive to.")

st.divider()
st.subheader("Why the savings concentrate at L1 / L1.5")
st.markdown(
    """
- **L1 (monitoring, checklist runs, RAG status, report generation, transient-alert
  acknowledgement)** is the most automatable — the copilot does threshold comparison,
  consolidation and stakeholder reporting continuously, with no shift premium.
- **L1.5 (triage & known-error remediation)** — the agent auto-runs failed BODS/SDI jobs,
  restarts stopped DP/SLT agents, and drafts escalations; humans confirm the riskier actions.
- **L2 (root-cause & change)** is *augmented, not replaced* — the agent assembles
  correlated evidence and a draft RCA, but human judgement stays in the loop, so deflection
  is intentionally conservative.
- The agent works **24×7 with no shift multiplier**, which is where the round-the-clock
  rota cost (≈5 FTE per seat) collapses.
    """
)
st.caption(
    "Model is illustrative and fully parameterised — tune seats, loaded costs, "
    "deflection and AI spend to your engagement. Token estimate uses claude-opus-4-8 "
    "list pricing; production blends caching and a cheaper model tier for routine work."
)
