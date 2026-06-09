"""Agentic AI ROI model — Agentic automation vs L1 / L1.5 / L2 human effort.

Transparent, fully parameterised cost model for a 24x7 SAP HANA monitoring
desk. Every assumption is an explicit input so the business case can be
defended line by line. Two fully-loaded-cost presets ship (India/offshore and
US/onshore); both are editable in the UI.

Cost logic
----------
For each tier:
    fte         = seats * shift_factor          # bodies to cover the rota
    baseline    = fte * loaded_cost             # current annual labour cost
    residual    = fte * (1 - deflection)        # humans still needed after AI
A tier's deflection is the share of its workload the agent handles
autonomously. AI cost = recurring platform/infra/token spend + amortised build.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from core.config import CLAUDE_PRICE_IN_PER_M, CLAUDE_PRICE_OUT_PER_M


# ── Presets ──────────────────────────────────────────────────────────
# Fully-loaded annual cost per FTE (salary + overhead + facilities + mgmt).
REGION_PRESETS = {
    "India / offshore": {"L1": 22_000, "L1.5": 32_000, "L2": 52_000},
    "US / onshore": {"L1": 85_000, "L1.5": 115_000, "L2": 155_000},
}

# Default deflection (share of tier workload an agentic platform can handle).
DEFAULT_DEFLECTION = {"L1": 0.80, "L1.5": 0.55, "L2": 0.30}

# FTE needed per concurrent seat for the stated coverage.
# 24x7x365 with shifts/leave/training ≈ 4.8–5.0; L2 often extended-hours + on-call.
DEFAULT_SHIFT_FACTOR = {"L1": 5.0, "L1.5": 5.0, "L2": 3.0}

DEFAULT_SEATS = {"L1": 2, "L1.5": 1, "L2": 1}


@dataclass
class TierInput:
    name: str
    seats: float
    loaded_cost: float
    shift_factor: float
    deflection: float

    @property
    def fte(self) -> float:
        return self.seats * self.shift_factor

    @property
    def baseline_cost(self) -> float:
        return self.fte * self.loaded_cost

    @property
    def residual_fte(self) -> float:
        return self.fte * (1 - self.deflection)

    @property
    def residual_cost(self) -> float:
        return self.residual_fte * self.loaded_cost

    @property
    def fte_reduced(self) -> float:
        return self.fte * self.deflection


@dataclass
class ROIInputs:
    tiers: list[TierInput]
    ai_platform_annual: float          # recurring infra + licensing + token spend
    ai_build_onetime: float            # one-time implementation/integration
    year1_adoption: float = 0.6        # fraction of steady-state deflection realised in year 1
    horizon_years: int = 3


def estimate_annual_token_cost(
    interactions_per_day: float,
    avg_input_tokens: float,
    avg_output_tokens: float,
) -> float:
    """Rough Claude token spend/year for agent insights + reports.

    Uses claude-opus-4-8 list pricing; real deployments typically run cheaper
    via prompt caching + a Haiku/Sonnet tier for routine classification.
    """
    per_interaction = (
        avg_input_tokens / 1_000_000 * CLAUDE_PRICE_IN_PER_M
        + avg_output_tokens / 1_000_000 * CLAUDE_PRICE_OUT_PER_M
    )
    return per_interaction * interactions_per_day * 365


def compute_roi(inp: ROIInputs) -> dict:
    baseline_annual = sum(t.baseline_cost for t in inp.tiers)
    residual_annual = sum(t.residual_cost for t in inp.tiers)          # steady state
    labour_saved_annual = baseline_annual - residual_annual           # steady state
    post_ai_annual = residual_annual + inp.ai_platform_annual
    net_annual_savings = baseline_annual - post_ai_annual
    pct_reduction = (net_annual_savings / baseline_annual) if baseline_annual else 0.0
    fte_reduced = sum(t.fte_reduced for t in inp.tiers)
    total_fte = sum(t.fte for t in inp.tiers)

    # Per-year cash flow with a year-1 adoption ramp.
    rows = []
    cumulative = -inp.ai_build_onetime
    payback_year = None
    for y in range(1, inp.horizon_years + 1):
        adoption = inp.year1_adoption if y == 1 else 1.0
        labour_saved = labour_saved_annual * adoption
        net = labour_saved - inp.ai_platform_annual
        cumulative += net  # one-time build already seeded into the opening cumulative
        if payback_year is None and cumulative >= 0:
            payback_year = y
        rows.append(
            {
                "year": y,
                "adoption": adoption,
                "labour_saved": labour_saved,
                "ai_cost": inp.ai_platform_annual,
                "net_savings": net,
                "cumulative_net": cumulative,
            }
        )

    total_labour_saved = sum(r["labour_saved"] for r in rows)
    total_ai_investment = inp.ai_build_onetime + inp.ai_platform_annual * inp.horizon_years
    net_benefit = total_labour_saved - total_ai_investment
    roi_pct = (net_benefit / total_ai_investment * 100) if total_ai_investment else 0.0

    # Payback in months from steady-state net (more intuitive than year buckets).
    payback_months = (
        inp.ai_build_onetime / (net_annual_savings / 12)
        if net_annual_savings > 0
        else None
    )

    return {
        "baseline_annual": baseline_annual,
        "residual_annual": residual_annual,
        "ai_platform_annual": inp.ai_platform_annual,
        "post_ai_annual": post_ai_annual,
        "net_annual_savings": net_annual_savings,
        "labour_saved_annual": labour_saved_annual,
        "pct_reduction": pct_reduction,
        "fte_reduced": fte_reduced,
        "total_fte": total_fte,
        "payback_months": payback_months,
        "roi_pct": roi_pct,
        "net_benefit_horizon": net_benefit,
        "total_ai_investment": total_ai_investment,
        "horizon_years": inp.horizon_years,
        "cashflow": rows,
        "per_tier": [
            {
                "name": t.name,
                "fte": t.fte,
                "baseline_cost": t.baseline_cost,
                "residual_cost": t.residual_cost,
                "fte_reduced": t.fte_reduced,
                "deflection": t.deflection,
            }
            for t in inp.tiers
        ],
    }


def compute_tco(
    tiers: list[TierInput],
    ai_token_annual: float,
    ai_infra_annual: float,
    ai_build_onetime: float,
    ai_governance_annual: float = 0.0,
    year1_adoption: float = 0.6,
    years: int = 5,
    salary_inflation: float = 0.05,
    ai_cost_decline: float = 0.15,
) -> dict:
    """5-year (configurable) TCO: human-only vs agentic-AI-augmented.

    Honest AI cost stack = residual humans + LLM tokens + infra/licensing +
    AI governance/oversight (MLOps, prompt-eng, model monitoring) + one-time build.
    Human salaries inflate yearly; AI unit (token/infra) costs decline yearly.
    """
    baseline_annual = sum(t.baseline_cost for t in tiers)
    labour_saved_annual = sum(t.baseline_cost - t.residual_cost for t in tiers)

    rows = []
    cum_human = cum_ai = 0.0
    breakeven_year = None
    for y in range(1, years + 1):
        infl = (1 + salary_inflation) ** (y - 1)
        decline = (1 - ai_cost_decline) ** (y - 1)
        adoption = year1_adoption if y == 1 else 1.0

        human_only = baseline_annual * infl
        residual_labour = (baseline_annual - labour_saved_annual * adoption) * infl
        token = ai_token_annual * decline
        infra = ai_infra_annual * decline
        governance = ai_governance_annual * infl
        build = ai_build_onetime if y == 1 else 0.0
        ai_total = residual_labour + token + infra + governance + build

        cum_human += human_only
        cum_ai += ai_total
        if breakeven_year is None and cum_ai <= cum_human:
            breakeven_year = y

        rows.append(
            {
                "year": y,
                "human_only": human_only,
                "ai_residual_labour": residual_labour,
                "ai_tokens": token,
                "ai_infra": infra,
                "ai_governance": governance,
                "ai_build": build,
                "ai_total": ai_total,
                "annual_saving": human_only - ai_total,
                "cum_human": cum_human,
                "cum_ai": cum_ai,
                "cum_saving": cum_human - cum_ai,
            }
        )

    return {
        "rows": rows,
        "years": years,
        "tco_human": cum_human,
        "tco_ai": cum_ai,
        "tco_saving": cum_human - cum_ai,
        "pct_saving": ((cum_human - cum_ai) / cum_human) if cum_human else 0.0,
        "breakeven_year": breakeven_year,
        "baseline_annual": baseline_annual,
    }


def default_tiers(region: str) -> list[TierInput]:
    costs = REGION_PRESETS[region]
    return [
        TierInput(
            name=tier,
            seats=DEFAULT_SEATS[tier],
            loaded_cost=costs[tier],
            shift_factor=DEFAULT_SHIFT_FACTOR[tier],
            deflection=DEFAULT_DEFLECTION[tier],
        )
        for tier in ("L1", "L1.5", "L2")
    ]
