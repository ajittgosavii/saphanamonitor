"""Agent Flow — visualise multi-agent issue resolution: HITL vs autonomous."""
from __future__ import annotations

import time

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from core.agentflow_svg import build_flow_svg
from core.app_state import get_consolidation, sidebar
from core.kpi_catalog import CATALOG_BY_KEY, rag_for
from core.remediation import actions_for_kpi
from core.ui import top_header
from core import store

st.set_page_config(page_title="Agent Flow", page_icon="🎬", layout="wide")

scenario = sidebar()
con = get_consolidation()

top_header("Agent Interaction & Resolution",
           "How the agents collaborate to resolve an issue — with and without a human in the loop",
           pill="🎬 Visualisation")

mode_label = st.radio("Resolution mode", ["Human-in-the-loop", "Autonomous (no human)"],
                      horizontal=True)
hitl = mode_label.startswith("Human")
mode = "hitl" if hitl else "autonomous"

# ── Interaction diagram ──────────────────────────────────────────────
st.markdown("#### Interaction diagram")
components.html(f'<div style="background:#fff;padding:6px;border-radius:8px;">'
                f'{build_flow_svg(mode)}</div>', height=320)

st.caption(
    "**Agents:** Detector (watches KPIs) → Triage (Claude diagnoses & picks the runbook) → "
    + ("**Human Approval** gate (operator signs off before any change) → "
       if hitl else
       "**Policy** gate (low-risk auto-approved; high-risk escalates to a human) → ")
    + "Executor (runs the runbook tool) → Verifier (re-checks the KPI) → Reporter (audit + notify). "
    "A continuous loop re-monitors after every action."
)

# ── Choose an issue to resolve ───────────────────────────────────────
st.divider()
st.markdown("#### Live resolution")

breaches = con.breaches
if breaches.empty:
    st.info("No active breaches in this scenario — using a canned example "
            "(SLT replication latency RED).")
    issue = {"key": "slt_latency", "name": "SLT Replication Latency",
             "value": 320.0, "unit": "s", "rag": "RED"}
else:
    names = breaches["name"].tolist()
    pick = st.selectbox("Pick an active issue", names)
    row = breaches[breaches["name"] == pick].iloc[0]
    issue = {"key": row["key"], "name": row["name"], "value": float(row["value"]),
             "unit": row["unit"], "rag": row["rag"]}

acts = actions_for_kpi(issue["key"])
action = acts[0] if acts else None
kpi = CATALOG_BY_KEY[issue["key"]]

# MTTR comparison (illustrative)
manual_min = action.manual_minutes if action else 30
APPROVAL_WAIT = 4  # min — operator response latency in HITL
hitl_min = APPROVAL_WAIT + 1
auto_min = 0.5
mt1, mt2, mt3 = st.columns(3)
mt1.metric("MTTR — manual (human only)", f"{manual_min} min")
mt2.metric("MTTR — HITL agent", f"~{hitl_min} min", delta=f"-{manual_min-hitl_min} min",
           delta_color="inverse")
mt3.metric("MTTR — autonomous agent", f"~{auto_min*60:.0f} s",
           delta=f"-{manual_min-auto_min:.0f} min", delta_color="inverse")

run = st.button("▶ Simulate resolution", type="primary")
if run:
    st.session_state.flow = {"key": issue["key"], "mode": mode,
                             "approved": False, "denied": False}

flow = st.session_state.get("flow")
active_flow = flow and flow["key"] == issue["key"] and flow["mode"] == mode


def card(icon: str, who: str, msg: str, color: str):
    st.markdown(
        f'<div style="border-left:4px solid {color};background:rgba(255,255,255,.78);'
        f'border:1px solid rgba(255,255,255,.55);border-radius:12px;padding:10px 14px;'
        f'margin:7px 0;backdrop-filter:blur(6px);">'
        f'<b>{icon} {who}</b><br><span style="color:#1d2d3e">{msg}</span></div>',
        unsafe_allow_html=True)


def beat(sec=0.55):
    time.sleep(sec)


if active_flow:
    if action is None:
        st.warning("No remediation action is mapped to this KPI.")
        st.stop()

    st.markdown("##### Agent transcript")
    card("🔎", "Detector",
         f"Detected <b>{issue['rag']}</b> — {issue['name']} = {issue['value']} "
         f"{issue['unit']} (amber {kpi.amber}, red {kpi.red}).", "#5b6b7b"); beat()
    card("🧠", "Triage Agent (Claude)",
         f"Diagnosis: {kpi.category} degradation from {kpi.source}. "
         f"Recommended runbook: <b>{action.label}</b> "
         f"(risk {action.risk}, normally {action.tier}).", "#0a6ed1"); beat()

    # ── Gate ─────────────────────────────────────────────────────────
    if hitl:
        if not flow["approved"] and not flow["denied"]:
            card("👤", "Approval Gate",
                 "Awaiting operator decision — <b>no change is made until you approve</b>.",
                 "#ed9b13")
            g1, g2 = st.columns(2)
            if g1.button("✅ Approve", use_container_width=True):
                st.session_state.flow["approved"] = True
                st.rerun()
            if g2.button("✋ Deny", use_container_width=True):
                st.session_state.flow["denied"] = True
                st.rerun()
            st.stop()
        if flow["denied"]:
            card("✋", "Approval Gate", "Operator <b>denied</b> the action. "
                 "Agent stands down and logs the decision; no change made.", "#c62828")
            store.add_audit({"action": action.name, "label": action.label,
                             "target": issue["key"], "approval": "denied",
                             "scenario": scenario, "mode": "hitl",
                             "user": st.session_state.get("user", "operator")})
            st.stop()
        card("👤", "Approval Gate", "Operator <b>approved</b>. Handing to Executor.",
             "#2e7d32"); beat()
    else:
        if action.risk == "high":
            card("⚙️", "Policy Gate",
                 f"<b>{action.label}</b> is <b>high-risk</b> → autonomous policy "
                 "<b>escalates to a human</b> rather than auto-executing. "
                 "(Autonomy is bounded by risk.)", "#ed9b13")
            store.add_audit({"action": action.name, "label": action.label,
                             "target": issue["key"], "approval": "escalated",
                             "scenario": scenario, "mode": "autonomous",
                             "user": "policy"})
            st.info("In autonomous mode, high-risk actions are escalated — switch to "
                    "Human-in-the-loop to approve, or pick a low-risk issue.")
            st.stop()
        card("⚙️", "Policy Gate",
             f"Risk = {action.risk} → <b>auto-approved</b> by policy. Proceeding.",
             "#2e7d32"); beat()

    # ── Execute / Verify / Report ────────────────────────────────────
    card("🛠️", "Executor", f"Executing <b>{action.label}</b> via the source-system tool…",
         "#15c2c9"); beat()
    new_val = kpi.baseline
    card("✅", "Verifier",
         f"Re-checked {issue['name']}: {issue['value']} → <b>{new_val} {issue['unit']}</b> "
         f"— status now <b>{rag_for(kpi, new_val)}</b>. Issue resolved.", "#2e7d32"); beat()
    mttr = hitl_min if hitl else auto_min
    card("📝", "Reporter",
         f"Logged to audit trail; stakeholders notified. Resolution time "
         f"≈ <b>{mttr} min</b> vs ~{manual_min} min manual "
         f"(deflected ~{action.manual_minutes} min of {action.tier} effort).", "#5b6b7b")
    store.add_audit({"action": action.name, "label": action.label, "target": issue["key"],
                     "risk": action.risk, "tier": action.tier,
                     "minutes": action.manual_minutes,
                     "approval": "approved" if hitl else "auto",
                     "scenario": scenario, "mode": mode,
                     "user": st.session_state.get("user", "operator")})
    st.success(f"✅ Resolved via {mode_label} — {action.label}.")

# ── Mode comparison ──────────────────────────────────────────────────
st.divider()
st.markdown("#### When to use which")
cc1, cc2 = st.columns(2)
with cc1:
    st.markdown(
        "**👤 Human-in-the-loop**\n"
        "- Agent detects, diagnoses, and *proposes*; human approves before any change.\n"
        "- Best for **high-risk / irreversible** actions (cancel txn, resize, change requests).\n"
        "- Slower MTTR (approval latency) but maximum control & auditability.\n"
        "- The trust-building default for early rollout.")
with cc2:
    st.markdown(
        "**⚙️ Autonomous (no human)**\n"
        "- Agent detects, decides, and *executes* low-risk runbooks 24×7 with no wait.\n"
        "- High-risk actions are **auto-escalated** to a human (bounded autonomy).\n"
        "- Fastest MTTR — collapses repetitive L1/L1.5 toil.\n"
        "- Enable per-action once the audit trail has earned trust.")

st.markdown("**Mean-time-to-resolve, by model**")
fig = go.Figure(go.Bar(
    x=["Manual (human only)", "HITL agent", "Autonomous agent"],
    y=[manual_min, hitl_min, auto_min],
    marker_color=["#c62828", "#ed9b13", "#2e7d32"],
    text=[f"{manual_min} min", f"~{hitl_min} min", f"~{auto_min*60:.0f} s"],
    textposition="outside"))
fig.update_layout(height=320, yaxis_title="MTTR (minutes)", margin=dict(l=0, r=0, t=10, b=0))
st.plotly_chart(fig, use_container_width=True)
st.caption("MTTR figures are illustrative — autonomous removes approval-wait and shift "
           "hand-off latency; HITL trades some speed for human control on risky actions.")
