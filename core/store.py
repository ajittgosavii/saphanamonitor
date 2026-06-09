"""File-backed store for comments, archived reports, and the remediation audit log.

The architecture stores KPI artifacts in SharePoint and lets the monitoring team
comment. Here we persist to small JSON files under ``_store/`` so state survives
Streamlit reruns and is shared across users of a running app (on Streamlit Cloud
the filesystem is ephemeral across restarts — fine for a prototype).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_store")
_FILES = {
    "comments": os.path.join(_DIR, "comments.json"),
    "reports": os.path.join(_DIR, "reports.json"),
    "audit": os.path.join(_DIR, "audit.json"),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _load(kind: str) -> list[dict]:
    path = _FILES[kind]
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(kind: str, rows: list[dict]) -> None:
    os.makedirs(_DIR, exist_ok=True)
    with open(_FILES[kind], "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)


# ── Comments ─────────────────────────────────────────────────────────
def add_comment(kpi_key: str, author: str, text: str) -> None:
    rows = _load("comments")
    rows.append({"ts": _now(), "kpi": kpi_key, "author": author, "text": text})
    _save("comments", rows)


def comments_for(kpi_key: str) -> list[dict]:
    return [c for c in _load("comments") if c["kpi"] == kpi_key]


def all_comments() -> list[dict]:
    return _load("comments")


# ── Archived reports ─────────────────────────────────────────────────
def archive_report(title: str, body: str) -> None:
    rows = _load("reports")
    rows.append({"ts": _now(), "title": title, "body": body})
    _save("reports", rows)


def reports() -> list[dict]:
    return _load("reports")


# ── Remediation audit log ────────────────────────────────────────────
def add_audit(entry: dict) -> None:
    rows = _load("audit")
    rows.append({"ts": _now(), **entry})
    _save("audit", rows)


def audit_log() -> list[dict]:
    return _load("audit")
