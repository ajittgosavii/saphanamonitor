"""Bring-your-own-KPI ingestion.

Lets a user replace the synthetic feed with a CSV of their real KPI readings —
the step from demo to pilot. Built-in KPIs only need (key, value); custom KPIs
need thresholds too. A downloadable sample documents the exact schema.
"""
from __future__ import annotations

import io

import pandas as pd

from core.kpi_catalog import CATALOG, CATALOG_BY_KEY

_COLUMNS = ["key", "name", "category", "source", "unit", "direction",
            "amber", "red", "value"]


def sample_dataframe() -> pd.DataFrame:
    """A ready-to-edit sample built from the catalog (baseline values)."""
    rows = []
    for k in CATALOG:
        rows.append({
            "key": k.key, "name": k.name, "category": k.category, "source": k.source,
            "unit": k.unit, "direction": k.direction, "amber": k.amber, "red": k.red,
            "value": k.baseline,
        })
    return pd.DataFrame(rows, columns=_COLUMNS)


def sample_csv_bytes() -> bytes:
    return sample_dataframe().to_csv(index=False).encode("utf-8")


def _rag(direction: str, value: float, amber: float, red: float) -> str:
    if direction == "high_bad":
        return "RED" if value >= red else ("AMBER" if value >= amber else "GREEN")
    return "RED" if value <= red else ("AMBER" if value <= amber else "GREEN")


def parse_uploaded(file) -> tuple[pd.DataFrame, list[str]]:
    """Parse an uploaded CSV into a consolidation-ready snapshot.

    Returns (snapshot_df, warnings). Raises ValueError on unusable input.
    """
    raw = pd.read_csv(file)
    raw.columns = [c.strip().lower() for c in raw.columns]
    if "key" not in raw.columns or "value" not in raw.columns:
        raise ValueError("CSV must contain at least 'key' and 'value' columns.")

    warnings: list[str] = []
    out = []
    for _, r in raw.iterrows():
        key = str(r["key"]).strip()
        try:
            value = float(r["value"])
        except (TypeError, ValueError):
            warnings.append(f"Skipped '{key}': value is not numeric.")
            continue

        cat = CATALOG_BY_KEY.get(key)
        if cat is not None:
            name = str(r.get("name") or cat.name)
            category = str(r.get("category") or cat.category)
            source = str(r.get("source") or cat.source)
            unit = str(r.get("unit") or cat.unit)
            direction = str(r.get("direction") or cat.direction)
            amber = float(r["amber"]) if pd.notna(r.get("amber")) else cat.amber
            red = float(r["red"]) if pd.notna(r.get("red")) else cat.red
            runbook = cat.runbook
        else:
            # Custom KPI — thresholds + direction required.
            missing = [c for c in ("amber", "red", "direction") if c not in raw.columns
                       or pd.isna(r.get(c))]
            if missing:
                warnings.append(
                    f"Skipped custom KPI '{key}': missing {', '.join(missing)} "
                    "(custom KPIs need amber, red, direction).")
                continue
            direction = str(r["direction"]).strip()
            if direction not in ("high_bad", "low_bad"):
                warnings.append(f"Skipped '{key}': direction must be high_bad or low_bad.")
                continue
            name = str(r.get("name") or key)
            category = str(r.get("category") or "Custom")
            source = str(r.get("source") or "Custom")
            unit = str(r.get("unit") or "")
            amber, red = float(r["amber"]), float(r["red"])
            runbook = "Refer to the relevant source-system runbook."

        out.append({
            "ts": pd.Timestamp.utcnow().floor("h"), "key": key, "name": name,
            "category": category, "source": source, "unit": unit,
            "value": round(value, 2), "rag": _rag(direction, value, amber, red),
            "amber": amber, "red": red, "direction": direction, "runbook": runbook,
        })

    if not out:
        raise ValueError("No usable rows found. Check the schema against the sample.")
    df = pd.DataFrame(out)
    order = {"RED": 0, "AMBER": 1, "GREEN": 2}
    return df.sort_values("rag", key=lambda s: s.map(order)).reset_index(drop=True), warnings
