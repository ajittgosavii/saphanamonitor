"""Copilot Agent — Claude chat + trend analysis, grounded by OpenAI RAG."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from agents.claude_agent import chat_stream, narrate_trends
from core.app_state import get_consolidation, get_history, get_vector_store, sidebar
from core.kpi_engine import consolidated_report_text, trend_summary, trend_window
from core.ui import top_header

st.set_page_config(page_title="Copilot Agent", page_icon="🤖", layout="wide")

scenario = sidebar()
con = get_consolidation()
history_df = get_history()
vstore = get_vector_store()
report_text = consolidated_report_text(con, scenario)

top_header("HANA Monitoring Copilot",
           "Claude reasoning grounded by OpenAI-embedded KPI retrieval",
           pill=f"🤖 retrieval: {vstore.mode}")

tab_chat, tab_trends = st.tabs(["💬 Chat for insights", "📈 Trend analysis (3/7/30/90d)"])

# ── Chat ─────────────────────────────────────────────────────────────
with tab_chat:
    if "chat" not in st.session_state:
        st.session_state.chat = []

    st.markdown("**Try:**")
    suggestions = [
        "What needs attention right now and why?",
        "Which replication KPIs are at risk and what's the runbook?",
        "What can the agent auto-remediate vs escalate to L2?",
        "Summarise the current health for a stakeholder in 3 bullets.",
    ]
    cols = st.columns(len(suggestions))
    clicked = None
    for col, s in zip(cols, suggestions):
        if col.button(s, use_container_width=True):
            clicked = s

    for m in st.session_state.chat:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    prompt = st.chat_input("Ask about the current HANA landscape…") or clicked
    if prompt:
        st.session_state.chat.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        retrieved = vstore.search(prompt, k=6)
        with st.chat_message("assistant"):
            with st.expander("🔎 Retrieved KPI context", expanded=False):
                for d in retrieved:
                    st.markdown(f"- **{d['title']}** [{d.get('rag','?')}] "
                                f"· score {d.get('score', 0):.2f}")
            response = st.write_stream(
                chat_stream(st.session_state.chat, report_text, retrieved)
            )
        st.session_state.chat.append({"role": "assistant", "content": response})

    if st.session_state.chat and st.button("Clear conversation"):
        st.session_state.chat = []
        st.rerun()

# ── Trends ───────────────────────────────────────────────────────────
with tab_trends:
    days = st.radio("Trend window", [3, 7, 30, 90], index=2, horizontal=True)
    summaries = [
        s for s in (trend_summary(history_df, k, days) for k in con.snapshot["key"])
        if s
    ]
    worsening = [s for s in summaries if s["worsening"]]
    worsening.sort(key=lambda s: s["pct_time_in_breach"], reverse=True)

    st.subheader(f"Claude trend briefing — last {days} days")
    if st.button("Generate trend briefing", type="primary"):
        with st.spinner("Analysing trends with Claude…"):
            st.session_state[f"trend_{days}"] = narrate_trends(summaries, days)
    if st.session_state.get(f"trend_{days}"):
        st.markdown(st.session_state[f"trend_{days}"])

    st.divider()
    st.subheader("KPIs trending toward trouble")
    if not worsening:
        st.success("No KPIs are degrading over this window.")
    for s in worsening[:6]:
        cc1, cc2 = st.columns([1, 2])
        with cc1:
            st.metric(
                s["name"],
                f"{s['latest']} {s['unit']}",
                delta=f"{s['delta']} ({s['direction']})",
                delta_color="inverse",
            )
            st.caption(f"{s['pct_time_in_breach']}% of window in breach")
        with cc2:
            sub = trend_window(history_df, s["key"], days)
            fig = go.Figure(go.Scatter(x=sub["ts"], y=sub["value"], mode="lines",
                                       line=dict(color="#c62828")))
            fig.add_hline(y=s["amber"], line_dash="dot", line_color="#ed9b13")
            fig.add_hline(y=s["red"], line_dash="dot", line_color="#c62828")
            fig.update_layout(height=160, margin=dict(l=0, r=0, t=4, b=0),
                              yaxis_title=s["unit"], xaxis_title="")
            st.plotly_chart(fig, use_container_width=True)
