"""HANA monitoring KPI catalog.

Each KPI maps to one of the input sources shown in the solution architecture
(Splunk, HANA Cockpit, BODS Console, CMC Console, SLT, HVR, tcVision, SDI) and
carries amber/red thresholds plus a synthetic-data profile (baseline, noise,
and a drift bias used to occasionally push a KPI into amber/red for demos).

`direction`:
    "high_bad"  -> value rising is worse (e.g. CPU %, replication latency)
    "low_bad"   -> value falling is worse (e.g. free memory %, success rate)
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Input sources from the architecture diagram.
SOURCES = [
    "Splunk",
    "HANA Cockpit",
    "BODS Console",
    "CMC Console (SAP BI)",
    "SLT",
    "HVR",
    "tcVision",
    "SDI",
]


@dataclass(frozen=True)
class KPIDef:
    key: str
    name: str
    category: str
    source: str
    unit: str
    direction: str           # "high_bad" | "low_bad"
    amber: float             # threshold into AMBER
    red: float               # threshold into RED
    baseline: float          # typical healthy value
    noise: float             # +/- random spread
    runbook: str             # remediation hint shown in checklist / agent context
    drift_bias: float = 0.0  # nudges synthetic value toward trouble (0..1)


CATALOG: list[KPIDef] = [
    # ── Core HANA platform (HANA Cockpit) ────────────────────────────
    KPIDef("cpu_util", "CPU Utilization", "Performance", "HANA Cockpit", "%",
           "high_bad", 80, 92, 45, 12,
           "Identify top CPU statements via M_EXPENSIVE_STATEMENTS; check for runaway "
           "queries; review savepoint/merge activity; consider workload class limits.",
           drift_bias=0.25),
    KPIDef("mem_used", "Memory Used (of allocation limit)", "Performance", "HANA Cockpit", "%",
           "high_bad", 83, 94, 62, 10,
           "Check column store unloads, delta merge backlog, and heap allocators "
           "(M_HEAP_MEMORY); validate global_allocation_limit; plan resize if sustained.",
           drift_bias=0.30),
    KPIDef("disk_data_used", "Data Volume Disk Usage", "Capacity", "HANA Cockpit", "%",
           "high_bad", 80, 90, 58, 8,
           "Review data volume autogrow; reclaim with persistence GC; check for orphaned "
           "shadow pages; forecast growth vs filesystem headroom.",
           drift_bias=0.20),
    KPIDef("log_disk_used", "Log Volume Disk Usage", "Capacity", "HANA Cockpit", "%",
           "high_bad", 75, 88, 40, 12,
           "Confirm log backups are running (full log area = DB hang risk); check "
           "log_mode=normal; verify backup catalog and free log segments.",
           drift_bias=0.18),
    KPIDef("savepoint_dur", "Savepoint Duration", "Performance", "HANA Cockpit", "s",
           "high_bad", 90, 180, 25, 18,
           "Long savepoints stall commits. Check I/O latency on data volume, "
           "blocked phases (critical phase), and concurrent backup load.",
           drift_bias=0.12),
    KPIDef("blocked_txn", "Blocked Transactions", "Availability", "HANA Cockpit", "count",
           "high_bad", 5, 20, 0, 2,
           "Inspect M_BLOCKED_TRANSACTIONS / lock chains; identify the blocking session; "
           "decide on cancel vs wait; check for long-running DML.",
           drift_bias=0.10),
    KPIDef("alerts_open", "Open HANA Alerts (priority>=Medium)", "Availability", "HANA Cockpit", "count",
           "high_bad", 8, 25, 2, 4,
           "Triage by priority in the Alerts app; auto-close transient; correlate with "
           "checks 1/5/16 (memory, disk, license).",
           drift_bias=0.15),

    # ── Logs / observability (Splunk) ────────────────────────────────
    KPIDef("error_rate", "Application Error Rate", "Observability", "Splunk", "errors/min",
           "high_bad", 15, 50, 3, 6,
           "Pivot Splunk on error signature; correlate with deploy/change events; "
           "check upstream dependency health and indexserver trace.",
           drift_bias=0.22),
    KPIDef("idx_restart", "Indexserver Restarts (24h)", "Availability", "Splunk", "count",
           "high_bad", 1, 2, 0, 0.4,
           "Any restart is investigated: check OOM dumps, crashdumps in trace dir, "
           "and HA failover events; open SAP incident if recurring.",
           drift_bias=0.06),

    # ── Data Services jobs (BODS Console) ────────────────────────────
    KPIDef("bods_failed", "BODS Failed Jobs (24h)", "Data Integration", "BODS Console", "count",
           "high_bad", 2, 6, 0, 1.5,
           "Open job error log in Data Services Mgmt Console; check source/target "
           "connectivity, datastore creds, and rejected-row thresholds; reschedule.",
           drift_bias=0.18),
    KPIDef("bods_latency", "BODS Batch Window Overrun", "Data Integration", "BODS Console", "min",
           "high_bad", 20, 60, 0, 12,
           "Identify the long-pole dataflow; review degree of parallelism, pushdown "
           "to HANA, and lookup caching; check source extract size.",
           drift_bias=0.14),

    # ── BI platform (CMC Console) ────────────────────────────────────
    KPIDef("cmc_failed_inst", "BI Failed Report Instances (24h)", "BI Platform", "CMC Console (SAP BI)", "count",
           "high_bad", 5, 15, 1, 3,
           "Review failed instances in CMC > Instance Manager; check Web Intelligence/"
           "Crystal processing servers, scheduling, and HANA connection pool.",
           drift_bias=0.12),
    KPIDef("cmc_svc_down", "BI Services Down", "BI Platform", "CMC Console (SAP BI)", "count",
           "high_bad", 1, 2, 0, 0.5,
           "Check Servers list in CMC; restart Disabled/Stopped servers; verify SIA "
           "and CMS DB connectivity.",
           drift_bias=0.05),

    # ── Real-time replication (SLT) ──────────────────────────────────
    KPIDef("slt_latency", "SLT Replication Latency", "Replication", "SLT", "s",
           "high_bad", 60, 300, 8, 25,
           "Check LTRC for the mass transfer ID; review reading/calculation/writing "
           "job balance; increase data transfer jobs; look for long-running source LUWs.",
           drift_bias=0.28),
    KPIDef("slt_errors", "SLT Tables in Error", "Replication", "SLT", "count",
           "high_bad", 1, 4, 0, 1,
           "In LTRC, identify error tables; resolve structure changes / triggers; "
           "re-start replication for affected tables.",
           drift_bias=0.10),

    # ── HVR replication ──────────────────────────────────────────────
    KPIDef("hvr_latency", "HVR Channel Latency", "Replication", "HVR", "s",
           "high_bad", 45, 180, 10, 20,
           "Check HVR capture/integrate latency; review channel state, network, and "
           "target apply throughput; resolve capture backlog.",
           drift_bias=0.16),

    # ── tcVision (mainframe data sync) ───────────────────────────────
    KPIDef("tcv_backlog", "tcVision Change Backlog", "Replication", "tcVision", "k-rows",
           "high_bad", 50, 200, 5, 30,
           "Review tcVision manager for capture vs apply rate; check z/OS capture agent "
           "and target loader threads; clear backlog before batch window.",
           drift_bias=0.14),

    # ── SDI (Smart Data Integration) ─────────────────────────────────
    KPIDef("sdi_agent_down", "SDI DP Agents Down", "Data Integration", "SDI", "count",
           "high_bad", 1, 2, 0, 0.5,
           "Check Data Provisioning Agent status; restart agent service; validate agent-"
           "to-HANA connectivity and adapter registration.",
           drift_bias=0.07),
    KPIDef("sdi_flowgraph_fail", "SDI Flowgraph Failures (24h)", "Data Integration", "SDI", "count",
           "high_bad", 2, 6, 0, 1.5,
           "Inspect task monitor (M_TASK_*); review remote source availability and "
           "target partitioning; re-run failed flowgraph.",
           drift_bias=0.12),

    # ── Backup / DR (cross-cutting, surfaced in HANA Cockpit) ────────
    KPIDef("backup_age", "Hours Since Last Successful Backup", "Backup & DR", "HANA Cockpit", "h",
           "high_bad", 26, 48, 6, 6,
           "Confirm backint/file backup schedule; check backup catalog for failures; "
           "validate log backups; a stale backup is a recoverability risk.",
           drift_bias=0.10),

    # ── Availability (low_bad example) ───────────────────────────────
    KPIDef("uptime", "Service Availability (rolling 24h)", "Availability", "Splunk", "%",
           "low_bad", 99.5, 99.0, 99.97, 0.15,
           "Correlate dips with indexserver restarts / failovers; compute against SLA; "
           "produce RCA for any breach below 99.5%.",
           drift_bias=0.10),
]

CATALOG_BY_KEY: dict[str, KPIDef] = {k.key: k for k in CATALOG}
CATEGORIES = sorted({k.category for k in CATALOG})


def rag_for(kpi: KPIDef, value: float) -> str:
    """Return 'GREEN' | 'AMBER' | 'RED' for a value against a KPI's thresholds."""
    if kpi.direction == "high_bad":
        if value >= kpi.red:
            return "RED"
        if value >= kpi.amber:
            return "AMBER"
        return "GREEN"
    # low_bad
    if value <= kpi.red:
        return "RED"
    if value <= kpi.amber:
        return "AMBER"
    return "GREEN"
