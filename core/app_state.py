"""Shared Streamlit state + sidebar, used by every page."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from agents.embeddings import KPIVectorStore
from core import ui
from core.config import SETTINGS
from core.data_generator import SCENARIOS, generate_history, latest_snapshot
from core.kpi_engine import Consolidation, consolidate, kpi_documents


@st.cache_data(show_spinner=False)
def _history(scenario: str) -> pd.DataFrame:
    return generate_history(scenario=scenario)


@st.cache_resource(show_spinner="Embedding KPI report (OpenAI)…")
def _vector_store(scenario: str) -> KPIVectorStore:
    hist = _history(scenario)
    con = consolidate(latest_snapshot(hist))
    return KPIVectorStore(kpi_documents(con))


def get_scenario() -> str:
    return st.session_state.get("scenario", list(SCENARIOS)[0])


def get_history() -> pd.DataFrame:
    return _history(get_scenario())


def get_consolidation() -> Consolidation:
    return consolidate(latest_snapshot(get_history()))


def get_vector_store() -> KPIVectorStore:
    return _vector_store(get_scenario())


def _provider_badges() -> None:
    claude = "🟢 live" if SETTINGS.claude_available else "⚪ mock"
    openai = "🟢 live" if SETTINGS.openai_available else "⚪ keyword"
    st.sidebar.markdown(
        f"**Claude (reasoning):** {claude}  \n"
        f"**OpenAI (embeddings):** {openai}",
    )
    if not SETTINGS.claude_available:
        st.sidebar.caption(
            "Running in demo mode — add ANTHROPIC_API_KEY (and optionally "
            "OPENAI_API_KEY) in `.env` or Streamlit secrets to enable live AI."
        )


def sidebar() -> str:
    # Enterprise theme + auth gate run before any page content.
    ui.inject_theme()
    ui.require_login()

    st.sidebar.title("🩺 HANA Monitor")
    st.sidebar.caption("AI-infused proactive monitoring")
    scenario = st.sidebar.selectbox(
        "Operating scenario",
        list(SCENARIOS),
        index=list(SCENARIOS).index(get_scenario()),
        help="Drives the synthetic KPI feed so you can demo healthy ops vs incidents.",
    )
    st.session_state["scenario"] = scenario
    if st.sidebar.button("🔄 Re-run extraction (refresh KPIs)"):
        _history.clear()
        _vector_store.clear()
        st.rerun()
    st.sidebar.divider()
    _provider_badges()
    ui.logout_button()
    return scenario
