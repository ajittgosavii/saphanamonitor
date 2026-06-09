"""Remediation action catalog — the agent's 'hands'.

Each runbook is promoted to an executable *tool* the Copilot can call. Actions
carry a risk tier (low actions are auto-approve-eligible; medium/high always
require explicit human sign-off), the L1/L1.5/L2 toil-minutes they would cost a
human (the ROI tie-in), and a simulated effect that moves the target KPI back
into GREEN so the closed loop is visible end-to-end.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from core.kpi_catalog import CATALOG_BY_KEY, rag_for


@dataclass(frozen=True)
class ActionDef:
    name: str
    label: str
    description: str          # also used as the Claude tool description
    kpi_keys: tuple[str, ...]
    risk: str                 # "low" | "medium" | "high"
    manual_minutes: int       # human handling time this deflects
    tier: str                 # which human tier normally does this
    creates_incident: bool = False   # high-risk investigations: no auto-fix, raise ticket

    @property
    def auto_eligible(self) -> bool:
        return self.risk == "low" and not self.creates_incident


ACTION_CATALOG: list[ActionDef] = [
    ActionDef("ack_transient_alerts", "Acknowledge transient alerts",
              "Triage and acknowledge transient/auto-clearing HANA alerts in the Alerts app.",
              ("alerts_open",), "low", 10, "L1"),
    ActionDef("rerun_bods_job", "Re-run failed BODS job",
              "Re-run a failed BODS batch job from the Data Services Management Console after "
              "validating connectivity and rejected-row thresholds.",
              ("bods_failed", "bods_latency"), "low", 20, "L1.5"),
    ActionDef("rerun_sdi_flowgraph", "Re-run failed SDI flowgraph",
              "Re-run a failed SDI flowgraph/task after checking remote source availability.",
              ("sdi_flowgraph_fail",), "low", 20, "L1.5"),
    ActionDef("restart_dp_agent", "Restart SDI DP agent",
              "Restart a stopped SDI Data Provisioning agent service and re-validate registration.",
              ("sdi_agent_down",), "low", 15, "L1.5"),
    ActionDef("trigger_backup", "Trigger on-demand backup",
              "Kick off an on-demand data + log backup to clear a stale-backup recoverability risk.",
              ("backup_age",), "low", 20, "L1.5"),
    ActionDef("restart_bi_service", "Restart BI service",
              "Restart a stopped/disabled BI processing server in CMC and reprocess failed instances.",
              ("cmc_svc_down", "cmc_failed_inst"), "medium", 25, "L1.5"),
    ActionDef("add_slt_transfer_jobs", "Add SLT transfer jobs",
              "Increase SLT data transfer jobs for the mass-transfer ID to drain replication latency.",
              ("slt_latency", "slt_errors"), "medium", 30, "L2"),
    ActionDef("resync_hvr_channel", "Resync HVR channel",
              "Resolve HVR capture/integrate backlog and resync the channel.",
              ("hvr_latency",), "medium", 25, "L2"),
    ActionDef("flush_tcvision_backlog", "Drain tcVision backlog",
              "Scale tcVision apply threads to clear the change backlog before the batch window.",
              ("tcv_backlog",), "medium", 30, "L2"),
    ActionDef("trigger_log_backup", "Trigger log backup",
              "Run log backups to free the log volume and remove the DB-hang risk.",
              ("log_disk_used",), "medium", 15, "L1.5"),
    ActionDef("reclaim_data_volume", "Reclaim data volume",
              "Run persistence GC / reclaim to recover data-volume space.",
              ("disk_data_used",), "medium", 30, "L2"),
    ActionDef("throttle_runaway_query", "Throttle runaway query",
              "Identify and throttle/cancel the top CPU statement via workload class limits.",
              ("cpu_util", "error_rate"), "medium", 25, "L2"),
    ActionDef("kill_blocking_txn", "Cancel blocking transaction",
              "Cancel the head blocker in the lock chain to release blocked transactions.",
              ("blocked_txn",), "high", 20, "L2"),
    ActionDef("request_memory_resize", "Raise memory-resize change",
              "Raise a change request to lift the global allocation limit / resize the node.",
              ("mem_used",), "high", 120, "L2"),
    ActionDef("investigate_indexserver", "Open indexserver-restart RCA",
              "Collect crashdumps/OOM traces and open an SAP incident — investigation, not auto-fix.",
              ("idx_restart",), "high", 60, "L2", creates_incident=True),
]

ACTION_BY_NAME = {a.name: a for a in ACTION_CATALOG}


def actions_for_kpi(key: str) -> list[ActionDef]:
    return [a for a in ACTION_CATALOG if key in a.kpi_keys]


def tool_specs() -> list[dict]:
    """Anthropic tool definitions — one per remediation action."""
    specs = []
    for a in ACTION_CATALOG:
        specs.append(
            {
                "name": a.name,
                "description": a.description
                + f" (risk: {a.risk}; normally handled by {a.tier}). "
                "Call this only when one of its target KPIs is in AMBER or RED.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "target": {
                            "type": "string",
                            "description": "KPI key being remediated",
                            "enum": list(a.kpi_keys),
                        },
                        "justification": {
                            "type": "string",
                            "description": "Why this action is warranted (value vs threshold).",
                        },
                    },
                    "required": ["target", "justification"],
                },
            }
        )
    return specs


def apply_action(action: ActionDef, working: dict[str, float]) -> list[dict]:
    """Simulate executing an action: move its target KPI(s) back to a healthy value.

    `working` is a mutable {kpi_key: value} map. Returns per-KPI change records.
    Incident-only actions raise a ticket but don't change the metric.
    """
    changes = []
    for key in action.kpi_keys:
        if key not in working:
            continue
        kpi = CATALOG_BY_KEY[key]
        old = working[key]
        old_rag = rag_for(kpi, old)
        if action.creates_incident:
            new = old  # no auto-fix; the ticket is the outcome
        else:
            new = kpi.baseline  # healthy baseline is GREEN by construction
        working[key] = new
        changes.append(
            {
                "kpi": key,
                "name": kpi.name,
                "old": round(old, 2),
                "new": round(new, 2),
                "unit": kpi.unit,
                "old_rag": old_rag,
                "new_rag": rag_for(kpi, new),
                "incident": action.creates_incident,
            }
        )
    return changes
