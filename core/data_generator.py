"""Synthetic KPI generator — stands in for the extraction layer.

In the real architecture, Power Automate / BODS extract KPIs from each source
every 60 minutes (Scripts, PDFs via AI Builder, RPA). Here we synthesise a
deterministic-but-realistic time series so the prototype runs with zero
infrastructure. A fixed seed keeps a session reproducible; ``scenario`` lets a
demo force an incident.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .kpi_catalog import CATALOG, KPIDef, rag_for

SCENARIOS = {
    "Healthy operations": 0.0,
    "Month-end load surge": 0.6,
    "Replication incident": 0.9,
    "Capacity squeeze": 0.75,
}


def _value_for(kpi: KPIDef, rng: np.random.Generator, stress: float, t_frac: float) -> float:
    """Synthesise one KPI reading.

    stress  : 0..1 global scenario intensity
    t_frac  : 0..1 position in the window (lets incidents ramp over time)
    """
    # intensity ramps over the window; the x4 scale lets a high-bias KPI under a
    # high-stress scenario cross its RED threshold (span = red - baseline).
    intensity = stress * (0.55 + 0.45 * t_frac)
    drift = kpi.drift_bias * intensity * 4.0
    noise = rng.normal(0, kpi.noise * 0.4)

    span = abs(kpi.red - kpi.baseline)
    if kpi.direction == "high_bad":
        value = kpi.baseline + drift * span + noise
        return float(max(0.0, value))
    # low_bad: push value down toward red as drift rises
    value = kpi.baseline - drift * span + noise
    return float(value)


def generate_history(
    hours: int = 24 * 90,
    step_hours: int = 1,
    scenario: str = "Healthy operations",
    seed: int = 7,
) -> pd.DataFrame:
    """Return a long-format dataframe: ts, key, name, category, source, unit, value, rag.

    Default span is 90 days hourly to support 3/7/30/90-day trend analysis.
    """
    rng = np.random.default_rng(seed)
    stress = SCENARIOS.get(scenario, 0.0)

    end = pd.Timestamp.utcnow().floor("h")
    n = hours // step_hours
    timestamps = [end - pd.Timedelta(hours=step_hours * i) for i in range(n)][::-1]

    rows = []
    for kpi in CATALOG:
        # Per-KPI random offset so the series don't all move together.
        kpi_rng = np.random.default_rng(seed + hash(kpi.key) % 100_000)
        for idx, ts in enumerate(timestamps):
            t_frac = idx / max(1, n - 1)
            # Mild diurnal pattern on performance KPIs.
            diurnal = 1.0
            if kpi.category in ("Performance", "Data Integration", "Replication"):
                hour = ts.hour
                diurnal = 1.0 + 0.18 * np.sin((hour - 9) / 24 * 2 * np.pi)
            val = _value_for(kpi, kpi_rng, stress, t_frac) * diurnal
            if kpi.unit == "%":
                val = min(val, 100.0)
            rows.append(
                {
                    "ts": ts,
                    "key": kpi.key,
                    "name": kpi.name,
                    "category": kpi.category,
                    "source": kpi.source,
                    "unit": kpi.unit,
                    "value": round(val, 2),
                    "rag": rag_for(kpi, val),
                }
            )
    return pd.DataFrame(rows)


def latest_snapshot(history: pd.DataFrame) -> pd.DataFrame:
    """Most recent reading per KPI (the 'Consolidated KPI Data' list row)."""
    idx = history.groupby("key")["ts"].idxmax()
    snap = history.loc[idx].copy().reset_index(drop=True)
    return snap.sort_values(["rag", "category"], ascending=[True, True])
