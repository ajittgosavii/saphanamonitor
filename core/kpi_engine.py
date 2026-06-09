"""KPI processing engine — the 'PROCESS' box in the architecture.

Consolidate KPI data -> compare vs thresholds -> assign RAG status ->
summarise -> build the consolidated KPI report text that downstream
consumers (Power BI view, Copilot agent RAG store, stakeholder email) use.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .kpi_catalog import CATALOG_BY_KEY


def _thresholds(row) -> tuple:
    """(amber, red, runbook) for a snapshot row — catalog first, else row fields.

    Lets the engine handle uploaded/custom KPIs that aren't in the built-in catalog.
    """
    kpi = CATALOG_BY_KEY.get(row["key"])
    if kpi is not None:
        return kpi.amber, kpi.red, kpi.runbook
    return (row.get("amber"), row.get("red"),
            row.get("runbook", "Refer to the relevant source-system runbook."))


@dataclass
class Consolidation:
    snapshot: pd.DataFrame          # latest reading per KPI + rag
    counts: dict                    # {GREEN, AMBER, RED}
    by_category: pd.DataFrame       # category x rag counts
    health_score: float             # 0-100 weighted score
    breaches: pd.DataFrame          # AMBER/RED rows, worst first


_RAG_WEIGHT = {"GREEN": 1.0, "AMBER": 0.5, "RED": 0.0}
_RAG_ORDER = {"RED": 0, "AMBER": 1, "GREEN": 2}


def consolidate(snapshot: pd.DataFrame) -> Consolidation:
    snap = snapshot.copy()
    counts = snap["rag"].value_counts().to_dict()
    counts = {k: int(counts.get(k, 0)) for k in ("GREEN", "AMBER", "RED")}

    by_cat = (
        snap.pivot_table(index="category", columns="rag", values="key",
                         aggfunc="count", fill_value=0)
        .reindex(columns=["GREEN", "AMBER", "RED"], fill_value=0)
        .reset_index()
    )

    health = round(100 * snap["rag"].map(_RAG_WEIGHT).mean(), 1)

    breaches = snap[snap["rag"] != "GREEN"].copy()
    breaches["_order"] = breaches["rag"].map(_RAG_ORDER)
    breaches = breaches.sort_values(["_order", "category"]).drop(columns="_order")

    return Consolidation(
        snapshot=snap.sort_values(snap["rag"].map(_RAG_ORDER).name or "rag"),
        counts=counts,
        by_category=by_cat,
        health_score=health,
        breaches=breaches,
    )


def trend_window(history: pd.DataFrame, key: str, days: int) -> pd.DataFrame:
    """Slice one KPI's series to the last N days."""
    cutoff = history["ts"].max() - pd.Timedelta(days=days)
    sub = history[(history["key"] == key) & (history["ts"] >= cutoff)]
    return sub.sort_values("ts")


def trend_summary(history: pd.DataFrame, key: str, days: int) -> dict:
    """Compact stats for a KPI over N days — feeds the agent and charts."""
    sub = trend_window(history, key, days)
    if sub.empty:
        return {}
    vals = sub["value"]
    kpi = CATALOG_BY_KEY[key]
    first_half = vals.iloc[: max(1, len(vals) // 2)].mean()
    second_half = vals.iloc[len(vals) // 2 :].mean()
    delta = second_half - first_half
    direction = "rising" if delta > 0 else ("falling" if delta < 0 else "flat")
    worsening = (kpi.direction == "high_bad" and delta > 0) or (
        kpi.direction == "low_bad" and delta < 0
    )
    breach_pct = round(100 * (sub["rag"] != "GREEN").mean(), 1)
    return {
        "key": key,
        "name": kpi.name,
        "unit": kpi.unit,
        "days": days,
        "min": round(vals.min(), 2),
        "max": round(vals.max(), 2),
        "avg": round(vals.mean(), 2),
        "latest": round(vals.iloc[-1], 2),
        "delta": round(delta, 2),
        "direction": direction,
        "worsening": worsening,
        "pct_time_in_breach": breach_pct,
        "amber": kpi.amber,
        "red": kpi.red,
    }


def consolidated_report_text(con: Consolidation, scenario: str) -> str:
    """Human/LLM-readable 'Consolidated KPI Resultant' text.

    This is the single source of truth indexed into the RAG store and emailed
    to stakeholders — mirrors the 'one sheet with threshold values' artifact.
    """
    lines = [
        "SAP HANA UNIFIED MONITORING — CONSOLIDATED KPI REPORT",
        f"Scenario: {scenario}",
        f"Overall health score: {con.health_score}/100",
        f"Status counts — GREEN: {con.counts['GREEN']}  "
        f"AMBER: {con.counts['AMBER']}  RED: {con.counts['RED']}",
        "",
        "KPI DETAIL (source | value | threshold a/r | status):",
    ]
    for _, r in con.snapshot.iterrows():
        amber, red, _ = _thresholds(r)
        lines.append(
            f"- [{r['rag']}] {r['name']} ({r['category']}; {r['source']}): "
            f"{r['value']} {r['unit']}  (amber {amber}, red {red})"
        )
    if not con.breaches.empty:
        lines += ["", "ACTIVE BREACHES & RUNBOOK GUIDANCE:"]
        for _, r in con.breaches.iterrows():
            _, _, runbook = _thresholds(r)
            lines.append(f"- [{r['rag']}] {r['name']} = {r['value']} {r['unit']}")
            lines.append(f"    Runbook: {runbook}")
    return "\n".join(lines)


def kpi_documents(con: Consolidation) -> list[dict]:
    """Per-KPI documents for the RAG vector store (one chunk per KPI)."""
    docs = []
    for _, r in con.snapshot.iterrows():
        amber, red, runbook = _thresholds(r)
        text = (
            f"{r['name']} [{r['category']}] from {r['source']}. "
            f"Current value {r['value']} {r['unit']}, status {r['rag']}. "
            f"Thresholds: amber {amber}, red {red}. Runbook: {runbook}"
        )
        docs.append({"id": r["key"], "title": r["name"], "text": text, "rag": r["rag"]})
    return docs
