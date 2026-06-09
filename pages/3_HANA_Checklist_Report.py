"""HANA Checklist Report — the Claude-authored stakeholder email."""
from __future__ import annotations

import streamlit as st

from agents.claude_agent import generate_sme_report
from core.app_state import get_consolidation, sidebar
from core.kpi_engine import consolidated_report_text
from core.ui import top_header
from core import store

st.set_page_config(page_title="HANA Checklist Report", page_icon="📋", layout="wide")

scenario = sidebar()
con = get_consolidation()
report_text = consolidated_report_text(con, scenario)

top_header("HANA Checklist Report",
           "SME stakeholder report — the Claude-authored 'HANA Checklist Report' email body",
           pill=f"📋 {scenario}")

c1, c2, c3 = st.columns(3)
c1.metric("Health", f"{con.health_score}/100")
c2.metric("Breaches", con.counts["AMBER"] + con.counts["RED"])
c3.metric("Scenario", scenario)

colA, colB = st.columns([1, 1])
with colA:
    if st.button("🪄 Generate SME report (Claude)", type="primary"):
        with st.spinner("Drafting stakeholder report with Claude…"):
            st.session_state["sme_report"] = generate_sme_report(report_text, scenario)
with colB:
    recipients = st.text_input("Stakeholder recipients",
                               "hana-ops@example.com; bi-leads@example.com")

report = st.session_state.get("sme_report")
if report:
    st.divider()
    st.markdown(report)
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download report (.md)", report,
                       file_name="hana_checklist_report.md")
    if d2.button("📧 Trigger email flow + archive to SharePoint"):
        store.archive_report(f"HANA Checklist Report — {scenario}", report)
        st.success(f"Report archived and email flow triggered to: {recipients}")
else:
    st.info("Generate the report to produce the stakeholder email body.")

with st.expander("View raw consolidated KPI data (source artifact)"):
    st.code(report_text, language="text")

archived = store.reports()
if archived:
    st.divider()
    st.subheader("Archived reports (SharePoint library)")
    for r in reversed(archived):
        st.markdown(f"- _{r['ts']}_ · **{r['title']}**")
