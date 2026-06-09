"""Operating Model — how to visualise the AI-augmented monitoring TOM."""
from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from core.app_state import sidebar
from core.opmodel_svg import build_operating_model_svg
from core.ui import top_header

st.set_page_config(page_title="Operating Model", page_icon="🏛️", layout="wide")

sidebar()
top_header("Target Operating Model",
           "How to visualise the AI-augmented HANA monitoring operating model",
           pill="🏛️ TOM")

svg = build_operating_model_svg()
components.html(f'<div style="background:#fff;padding:8px;border-radius:8px;">{svg}</div>',
                height=680, scrolling=True)
st.download_button("⬇️ Download operating model (.svg)", svg,
                   file_name="hana_operating_model.svg", mime="image/svg+xml")

st.divider()
st.markdown("#### Responsibility shift — before vs after")
raci = pd.DataFrame([
    ("24×7 telemetry monitoring", "L1 (3 shifts)", "Agent (always-on)", "Automated"),
    ("Threshold check + RAG status", "L1", "Agent", "Automated"),
    ("Checklist run + consolidation", "L1", "Agent", "Automated"),
    ("Stakeholder reporting", "L1 / L1.5", "Agent (drafts)", "Automated + review"),
    ("Transient alert acknowledgement", "L1", "Agent", "Autonomous"),
    ("Re-run failed BODS/SDI job", "L1.5", "Agent (low-risk)", "Autonomous"),
    ("Restart stopped DP/SLT agent", "L1.5", "Agent (low-risk)", "Autonomous"),
    ("Add SLT jobs / drain backlog", "L2", "Agent + human approve", "HITL"),
    ("Cancel blocking txn / resize", "L2", "Human approve, agent executes", "HITL (high-risk)"),
    ("Root-cause analysis & change", "L2", "Human (agent assists)", "Human-led"),
    ("Policy, audit, agent governance", "—", "Human (new capability)", "Human-owned"),
], columns=["Task", "Before (who)", "After (who)", "Mode"])

mode_color = {"Automated": "#0a6ed1", "Automated + review": "#0a6ed1",
              "Autonomous": "#2e7d32", "HITL": "#ed9b13",
              "HITL (high-risk)": "#c62828", "Human-led": "#5b6b7b",
              "Human-owned": "#0b1f33"}
st.dataframe(
    raci.style.apply(lambda r: [f"color:{mode_color.get(r['Mode'],'#000')};font-weight:600"
                                if c == "Mode" else "" for c in r.index], axis=1),
    hide_index=True, use_container_width=True, height=430)

st.divider()
st.markdown("#### How I'd visualise this for stakeholders")
c1, c2 = st.columns(2)
with c1:
    st.markdown(
        "**Use four complementary views — each for a different audience:**\n\n"
        "1. **Layered capability stack** (above) — the *one-slide* exec view: telemetry → "
        "agentic layer → human-by-exception → governance. Shows *who owns what* at a glance.\n"
        "2. **Responsibility shift table** (above) — for delivery/ops leads: task-by-task "
        "before→after with the automation mode.\n"
        "3. **Agent Flow sequence** (🎬 page) — for architects: how agents actually interact "
        "to resolve an issue, HITL vs autonomous.\n"
        "4. **5-Year TCO + ROI** (📐/💰 pages) — for finance/sponsors: the money case.")
with c2:
    st.markdown(
        "**Design principles that make it land:**\n\n"
        "- **Colour-code by autonomy** (autonomous = green, HITL = amber, high-risk = red) "
        "so the risk posture is instantly readable.\n"
        "- **Show the loop and the escalation path** — stakeholders worry about runaway "
        "automation; the bounded-autonomy arrow (high-risk → human) answers that.\n"
        "- **Anchor on the 24×7 shift premium** — the single most persuasive number.\n"
        "- **Make governance a first-class band**, not a footnote — it's what earns trust "
        "for autonomy and is a *new* human capability the model creates.")
