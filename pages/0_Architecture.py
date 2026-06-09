"""Architecture page — renders the solution architecture as inline SVG."""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from core.app_state import sidebar
from core.architecture_svg import build_svg
from core.ui import top_header

st.set_page_config(page_title="Architecture", page_icon="🗺️", layout="wide")

sidebar()

top_header("Solution Architecture",
           "Vector (SVG) rendering of the AI-infused HANA monitoring architecture",
           pill="🗺️ Reference")

svg = build_svg()

# components.html renders the raw SVG faithfully (no Streamlit HTML sanitising).
components.html(
    f'<div style="background:#fff;padding:8px;border-radius:8px;">{svg}</div>',
    height=800,
    scrolling=True,
)

st.download_button(
    "⬇️ Download architecture (.svg)",
    svg,
    file_name="hana_monitoring_architecture.svg",
    mime="image/svg+xml",
)

with st.expander("Legend & data flow"):
    st.markdown(
        """
- **Input sources → Extraction/Orchestration** — Power Automate / BODS pull KPIs from
  Splunk, HANA Cockpit, BODS, CMC/SAP BI, SLT, HVR, tcVision and SDI every 60 minutes
  (Scripts · PDFs via AI Builder · RPA). *In the prototype: a synthetic multi-source feed.*
- **Process** — consolidate → compare vs thresholds → assign RAG → generate report.
- **Storage (SharePoint)** — consolidated KPI resultant + archive + team comments.
- **Power BI view** — consolidated dashboards (📊 Monitoring Dashboard page).
- **Copilot Agent (AI core)** — **Claude** reasons over the KPIs (chat, trends, SME
  reports), grounded by an **OpenAI**-embedded vector store (🤖 Copilot Agent page).
- **Monitoring Team** — review, comment, approve agent actions, trigger the email flow.
- **Stakeholder email** — the HANA Checklist Report (📋 page).
- **Agentic ROI** — the business case vs L1/L1.5/L2 effort (💰 page).
        """
    )
