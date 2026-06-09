"""Power-BI-style consolidated KPI dashboard."""
from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.app_state import get_consolidation, get_history, sidebar
from core.kpi_catalog import CATALOG_BY_KEY
from core.kpi_engine import trend_window
from core.ui import top_header
from core import store

st.set_page_config(page_title="Monitoring Dashboard", page_icon="📊", layout="wide")

scenario = sidebar()
con = get_consolidation()
history = get_history()

RAG_COLORS = {"GREEN": "#2e7d32", "AMBER": "#ed9b13", "RED": "#c62828"}

top_header("Monitoring Dashboard",
           "Consolidated KPI view — the Power BI / SharePoint 'Consolidated KPI Data' surface",
           pill=f"📊 {scenario}")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Overall health", f"{con.health_score}/100")
c2.metric("🟢 Green", con.counts["GREEN"])
c3.metric("🟠 Amber", con.counts["AMBER"])
c4.metric("🔴 Red", con.counts["RED"])

st.divider()
left, right = st.columns(2)

with left:
    st.subheader("Status by category")
    melted = con.by_category.melt(id_vars="category", var_name="rag", value_name="count")
    fig = px.bar(
        melted, x="count", y="category", color="rag", orientation="h",
        color_discrete_map=RAG_COLORS, category_orders={"rag": ["GREEN", "AMBER", "RED"]},
    )
    fig.update_layout(height=360, legend_title_text="", margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("KPIs by source")
    src = con.snapshot.groupby(["source", "rag"]).size().reset_index(name="count")
    fig2 = px.bar(
        src, x="source", y="count", color="rag",
        color_discrete_map=RAG_COLORS, category_orders={"rag": ["GREEN", "AMBER", "RED"]},
    )
    fig2.update_layout(height=360, legend_title_text="", xaxis_tickangle=-30,
                       margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig2, use_container_width=True)

st.divider()
st.subheader("Consolidated KPI table")

table = con.snapshot[["rag", "name", "category", "source", "value", "unit"]].rename(
    columns={"rag": "Status", "name": "KPI", "category": "Category",
             "source": "Source", "value": "Value", "unit": "Unit"}
)
st.dataframe(
    table.style.apply(
        lambda r: [f"color: {RAG_COLORS.get(r['Status'], '#000')}; font-weight:600"
                   if c == "Status" else "" for c in r.index],
        axis=1,
    ),
    use_container_width=True,
    hide_index=True,
    height=420,
)

st.divider()
st.subheader("KPI trend explorer")

names = con.snapshot.sort_values("name")["name"].tolist()
sel_name = st.selectbox("KPI", names)
sel_key = con.snapshot.loc[con.snapshot["name"] == sel_name, "key"].iloc[0]
kpi = CATALOG_BY_KEY[sel_key]
days = st.radio("Window (days)", [3, 7, 30, 90], index=2, horizontal=True)

sub = trend_window(history, sel_key, days)
fig3 = go.Figure()
fig3.add_trace(go.Scatter(x=sub["ts"], y=sub["value"], mode="lines",
                          name=kpi.name, line=dict(color="#0a6ed1")))
fig3.add_hline(y=kpi.amber, line_dash="dash", line_color=RAG_COLORS["AMBER"],
               annotation_text=f"Amber {kpi.amber}")
fig3.add_hline(y=kpi.red, line_dash="dash", line_color=RAG_COLORS["RED"],
               annotation_text=f"Red {kpi.red}")
fig3.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0),
                   yaxis_title=kpi.unit, xaxis_title="")
st.plotly_chart(fig3, use_container_width=True)

with st.expander("📝 Monitoring-team comments (SharePoint 'Add KPI comment')"):
    existing = store.comments_for(sel_key)
    for c in existing:
        st.markdown(f"- _{c['ts']}_ · **{c['author']}**: {c['text']}")
    with st.form(f"comment_{sel_key}", clear_on_submit=True):
        author = st.text_input("Your name", value="Monitoring Team")
        text = st.text_area("Comment")
        if st.form_submit_button("Add comment") and text.strip():
            store.add_comment(sel_key, author, text.strip())
            st.rerun()
