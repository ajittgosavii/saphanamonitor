"""Action Center — agent proposes remediations, human approves, harness executes.

This is the closed-loop, human-in-the-loop layer that turns the Copilot from
'advise' into 'act': Claude proposes remediation tool calls for active breaches,
a human approves/denies (low-risk actions can be auto-approved), the app
executes the simulated action so KPIs flip to GREEN, and every action is logged
with the L1/L1.5/L2 toil-minutes it deflected — the demonstrated-ROI tally.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from agents.claude_agent import propose_remediations
from core.app_state import get_consolidation, sidebar
from core.kpi_catalog import CATALOG_BY_KEY, rag_for
from core.remediation import ACTION_BY_NAME, apply_action
from core.ui import top_header
from core import store

st.set_page_config(page_title="Action Center", page_icon="🛠️", layout="wide")

scenario = sidebar()
con = get_consolidation()

top_header("Agent Action Center",
           "Agent proposes → human approves → harness executes · closed-loop remediation",
           pill="🛠️ Human-in-the-loop")

RAG_COLORS = {"GREEN": "#2e7d32", "AMBER": "#ed9b13", "RED": "#c62828"}
RISK_BADGE = {"low": "🟢 low", "medium": "🟠 medium", "high": "🔴 high"}
_RAG_WEIGHT = {"GREEN": 1.0, "AMBER": 0.5, "RED": 0.0}


# ── Working KPI state (mutable copy the agent acts on) ───────────────
def _init_work():
    if st.session_state.get("work_scenario") != scenario or "work" not in st.session_state:
        st.session_state.work = {r["key"]: float(r["value"])
                                 for _, r in con.snapshot.iterrows()}
        st.session_state.work_scenario = scenario
        st.session_state.pop("proposals", None)
        st.session_state.setdefault("session_minutes", 0)
        st.session_state.setdefault("session_actions", 0)


_init_work()
work: dict[str, float] = st.session_state.work


def current_breaches() -> list[dict]:
    out = []
    for key, val in work.items():
        kpi = CATALOG_BY_KEY[key]
        rag = rag_for(kpi, val)
        if rag != "GREEN":
            out.append({"key": key, "name": kpi.name, "value": round(val, 2),
                        "unit": kpi.unit, "rag": rag})
    order = {"RED": 0, "AMBER": 1}
    return sorted(out, key=lambda b: order[b["rag"]])


def health() -> float:
    rags = [rag_for(CATALOG_BY_KEY[k], v) for k, v in work.items()]
    return round(100 * sum(_RAG_WEIGHT[r] for r in rags) / len(rags), 1)


breaches = current_breaches()

# ── Top metrics ──────────────────────────────────────────────────────
m1, m2, m3, m4 = st.columns(4)
m1.metric("Live health", f"{health()}/100")
m2.metric("Open breaches", len(breaches))
m3.metric("Actions this session", st.session_state.session_actions)
m4.metric("Toil deflected", f"{st.session_state.session_minutes} min",
          help="L1/L1.5/L2 minutes the agent removed from the human queue this session.")

auto_low = st.toggle("Auto-approve low-risk actions (policy)", value=False,
                     help="When on, low-risk actions execute without a click. "
                          "Medium/high always require explicit approval.")

c1, c2, c3 = st.columns([1.4, 1, 1])
if c1.button("🤖 Have the agent propose remediations", type="primary",
             disabled=not breaches):
    with st.spinner("Agent planning remediations (Claude tool-use)…"):
        st.session_state.proposals = propose_remediations(
            con.snapshot.to_string(), breaches)
if c2.button("↩️ Reset landscape"):
    for k in ("work", "work_scenario", "proposals", "session_minutes", "session_actions"):
        st.session_state.pop(k, None)
    st.rerun()

if not breaches:
    st.success("✅ All KPIs are GREEN — nothing to remediate. "
               "Switch scenario in the sidebar to a busier landscape to see the loop.")

# ── Proposals ────────────────────────────────────────────────────────
proposals = st.session_state.get("proposals", [])


def _execute(prop: dict, mode: str):
    action = ACTION_BY_NAME[prop["name"]]
    changes = apply_action(action, work)
    st.session_state.session_actions += 1
    st.session_state.session_minutes += action.manual_minutes
    store.add_audit({
        "action": prop["name"], "label": action.label, "target": prop["target"],
        "risk": action.risk, "tier": action.tier, "minutes": action.manual_minutes,
        "approval": mode, "scenario": scenario,
        "justification": prop.get("justification", ""),
        "changes": changes, "user": st.session_state.get("user", "operator"),
    })


if proposals:
    st.divider()
    src = proposals[0].get("source", "rule")
    st.subheader(f"Proposed actions · {len(proposals)} "
                 f"({'Claude tool-use' if src == 'claude' else 'rule-based fallback'})")

    remaining = []
    auto_done = []
    for i, prop in enumerate(proposals):
        action = ACTION_BY_NAME.get(prop["name"])
        if action is None:
            continue
        # Auto-approve eligible low-risk actions when policy is on.
        if auto_low and action.auto_eligible:
            _execute(prop, "auto")
            auto_done.append(action.label)
            continue
        remaining.append((i, prop, action))

    if auto_done:
        st.info("⚙️ Auto-approved & executed (low-risk policy): " + ", ".join(auto_done))
        st.session_state.proposals = [p for _, p, _ in remaining]
        st.rerun()

    for i, prop, action in remaining:
        with st.container(border=True):
            a, b = st.columns([3, 2])
            with a:
                st.markdown(f"**{action.label}**  ·  {RISK_BADGE[action.risk]}  ·  "
                            f"normally **{action.tier}**")
                tgt = CATALOG_BY_KEY.get(prop["target"])
                if tgt:
                    st.caption(f"Target: {tgt.name} = {work.get(prop['target'], '?'):.1f} "
                               f"{tgt.unit}")
                st.markdown(f"_{prop.get('justification','')}_")
                st.caption(f"Deflects ~{action.manual_minutes} min of "
                           f"{action.tier} effort" +
                           (" · raises an incident (no auto-fix)" if action.creates_incident else ""))
            with b:
                if action.risk == "high":
                    st.warning("High-risk — explicit approval required.")
                ok = st.button("🔓 Approve & execute", key=f"ok_{i}",
                               use_container_width=True)
                deny = st.button("✋ Deny", key=f"no_{i}", use_container_width=True)
                if ok:
                    _execute(prop, "approved")
                    st.session_state.proposals.pop(
                        st.session_state.proposals.index(prop))
                    st.rerun()
                if deny:
                    store.add_audit({"action": prop["name"], "label": action.label,
                                     "target": prop["target"], "approval": "denied",
                                     "scenario": scenario,
                                     "user": st.session_state.get("user", "operator")})
                    st.session_state.proposals.pop(
                        st.session_state.proposals.index(prop))
                    st.rerun()

# ── Live landscape table ─────────────────────────────────────────────
st.divider()
st.subheader("Live landscape")
rows = []
for key, val in work.items():
    kpi = CATALOG_BY_KEY[key]
    rows.append({"Status": rag_for(kpi, val), "KPI": kpi.name,
                 "Value": round(val, 2), "Unit": kpi.unit, "Source": kpi.source})
df = pd.DataFrame(rows).sort_values(
    "Status", key=lambda s: s.map({"RED": 0, "AMBER": 1, "GREEN": 2}))
st.dataframe(
    df.style.apply(lambda r: [f"color:{RAG_COLORS.get(r['Status'],'#000')};font-weight:600"
                              if c == "Status" else "" for c in r.index], axis=1),
    hide_index=True, use_container_width=True, height=420,
)

# ── Audit trail ──────────────────────────────────────────────────────
audit = store.audit_log()
if audit:
    with st.expander(f"🧾 Remediation audit trail ({len(audit)} entries)"):
        for e in reversed(audit[-40:]):
            verb = {"auto": "auto-executed", "approved": "approved & executed",
                    "denied": "denied"}.get(e.get("approval"), e.get("approval", ""))
            st.markdown(f"- _{e['ts']}_ · **{e.get('label', e.get('action'))}** "
                        f"on `{e.get('target','')}` — {verb} by "
                        f"{e.get('user','operator')}"
                        + (f" (−{e['minutes']} min)" if e.get("minutes") else ""))
