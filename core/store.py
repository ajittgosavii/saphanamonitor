"""SharePoint-like store for the prototype.

The architecture stores KPI artifacts in a SharePoint library/list and lets the
monitoring team add comments. Here we keep that state in Streamlit session
state so the demo is stateless/serverless-friendly (no external storage).
"""
from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st


def _ns() -> dict:
    if "store" not in st.session_state:
        st.session_state.store = {"comments": [], "reports": []}
    return st.session_state.store


def add_comment(kpi_key: str, author: str, text: str) -> None:
    _ns()["comments"].append(
        {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "kpi": kpi_key,
            "author": author,
            "text": text,
        }
    )


def comments_for(kpi_key: str) -> list[dict]:
    return [c for c in _ns()["comments"] if c["kpi"] == kpi_key]


def all_comments() -> list[dict]:
    return list(_ns()["comments"])


def archive_report(title: str, body: str) -> None:
    _ns()["reports"].append(
        {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "title": title,
            "body": body,
        }
    )


def reports() -> list[dict]:
    return list(_ns()["reports"])
