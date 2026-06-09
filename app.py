"""SAP HANA Unified Monitoring Copilot — prototype home.

Streamlit multi-page app implementing the 'AI-Infused Automation for Proactive
HANA Monitoring' architecture: synthetic multi-source KPI extraction -> threshold
+ RAG consolidation -> Power-BI-style dashboard -> Claude Copilot (chat, trends,
SME reports, grounded by OpenAI embeddings) -> Agentic-AI-vs-FTE ROI.
"""
from __future__ import annotations

import streamlit as st

from core.app_state import get_consolidation, sidebar
from core.kpi_catalog import SOURCES
from core.ui import top_header

st.set_page_config(
    page_title="HANA Monitoring Copilot",
    page_icon="🩺",
    layout="wide",
)

scenario = sidebar()
con = get_consolidation()

top_header(
    "AI-Infused Automation for Proactive HANA Monitoring",
    "Claude (reasoning) + OpenAI (embeddings) · enterprise monitoring workbench",
    pill=f"Scenario: {scenario}",
)

# Headline health.
c1, c2, c3, c4 = st.columns(4)
c1.metric("Overall health", f"{con.health_score}/100")
c2.metric("🟢 Green", con.counts["GREEN"])
c3.metric("🟠 Amber", con.counts["AMBER"])
c4.metric("🔴 Red", con.counts["RED"])

if con.counts["RED"]:
    st.error(f"{con.counts['RED']} KPI(s) in RED under scenario “{scenario}”. "
             "Open the Copilot or Checklist Report for prioritised actions.")
elif con.counts["AMBER"]:
    st.warning(f"{con.counts['AMBER']} KPI(s) trending AMBER. Pre-emptive review advised.")
else:
    st.success("All monitored KPIs are within thresholds.")

st.divider()

left, right = st.columns([3, 2])

with left:
    st.subheader("How this maps to the solution architecture")
    st.markdown(
        """
| Architecture stage | In this prototype |
|---|---|
| **Input sources** (Splunk, HANA Cockpit, BODS, CMC/SAP BI, SLT, HVR, tcVision, SDI) | Synthetic multi-source KPI feed (`core/data_generator.py`) |
| **Extraction** (Power Automate / BODS · Scripts · PDFs · RPA, every 60 min) | "Re-run extraction" button regenerates the consolidated snapshot |
| **Process** (consolidate → compare thresholds → assign RAG → report) | `core/kpi_engine.py` — thresholds, RAG status, health score |
| **Storage** (SharePoint library/list) | Session store + comments (`core/store.py`) |
| **Power BI (WIP)** — consolidated KPI view | 📊 **Monitoring Dashboard** page |
| **Copilot Agent** — chat, 3/7/30/90d trends, SME reports | 🤖 **Copilot Agent** — Claude, grounded by OpenAI RAG |
| **Agent acts** (with human approval) | 🛠️ **Action Center** — closed-loop remediation + audit |
| **Stakeholder email** — HANA Checklist Report | 📋 **HANA Checklist Report** page |
| **Your own data** | 📥 **KPI Data Source** — upload a KPI CSV |
| **The business case** | 💰 **Agentic ROI** (+ sensitivity) · 📐 **5-Year TCO** (+ export) |
        """
    )
    st.info(
        "**Dual-LLM design:** Claude `claude-opus-4-8` does all reasoning "
        "(insights, trend narration, SME reports). OpenAI `text-embedding-3-small` "
        "embeds the consolidated KPI report into a vector store so Claude's answers "
        "are retrieved-grounded in the live KPIs."
    )

with right:
    st.subheader("Monitored sources")
    for s in SOURCES:
        n = (con.snapshot["source"] == s).sum()
        st.markdown(f"- **{s}** — {n} KPI(s)")
    st.subheader("Pages")
    st.markdown(
        "- 🗺️ Architecture\n"
        "- 📊 Monitoring Dashboard\n"
        "- 🤖 Copilot Agent\n"
        "- 🛠️ Action Center (agent acts w/ approval)\n"
        "- 🎬 Agent Flow (HITL vs autonomous)\n"
        "- 🏛️ Operating Model (target TOM)\n"
        "- 📋 HANA Checklist Report\n"
        "- 💰 Agentic ROI (+ sensitivity)\n"
        "- 📐 5-Year TCO (+ Excel/PPTX export)\n"
        "- 📥 KPI Data Source (CSV upload)"
    )
    st.caption("Use the left sidebar to switch scenario or refresh the KPI feed.")
