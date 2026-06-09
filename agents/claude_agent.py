"""Claude reasoning agent — the 'Copilot Agent' box in the architecture.

Claude (claude-opus-4-8) does all reasoning: chat-for-insights over the KPI
report (grounded by OpenAI-embedded RAG context), 3/7/30/90-day trend narration,
and the SME stakeholder report. Adaptive thinking + high effort per the
intelligence-sensitive nature of incident triage.

If no Anthropic key is present (or MOCK_MODE), every entry point falls back to a
deterministic, context-grounded template so the prototype is fully demoable on
Streamlit Community Cloud with no keys.
"""
from __future__ import annotations

from collections.abc import Iterator

from core.config import SETTINGS
from core.remediation import ACTION_BY_NAME, actions_for_kpi, tool_specs

SYSTEM_PROMPT = """You are the SAP HANA Monitoring Copilot, an L1/L2 site-reliability \
assistant for a 24x7 HANA + BI + data-replication landscape (sources: Splunk, HANA \
Cockpit, BODS, SAP BI / CMC, SLT, HVR, tcVision, SDI).

You are given the current consolidated KPI report and retrieved KPI context. Ground \
every statement in that context — cite the KPI name, its value, and its RAG status. \
Do not invent metrics that are not present.

For an operations audience:
- Lead with the answer. Be concise and specific; no preamble.
- When something is AMBER/RED, give the concrete next action from its runbook and \
name the source console to use (e.g. LTRC for SLT, CMC Instance Manager for BI).
- Quantify trends with numbers (avg, delta, % time in breach) when the data is given.
- Distinguish what an agent can auto-remediate (restart a stopped agent, re-run a \
failed job, acknowledge transient alerts) from what needs human L2 judgement.
If asked something the KPI context cannot answer, say so plainly."""


def _client():
    import anthropic

    return anthropic.Anthropic(api_key=SETTINGS.anthropic_api_key)


def _format_context(report_text: str, retrieved: list[dict]) -> str:
    ctx = ["=== CONSOLIDATED KPI REPORT ===", report_text]
    if retrieved:
        ctx.append("\n=== MOST RELEVANT KPIs (retrieved) ===")
        for d in retrieved:
            ctx.append(f"- {d['title']} [{d.get('rag','?')}]: {d['text']}")
    return "\n".join(ctx)


# ── Chat (streaming) ─────────────────────────────────────────────────
def chat_stream(
    history: list[dict],
    report_text: str,
    retrieved: list[dict],
) -> Iterator[str]:
    """Yield response text chunks for a chat turn.

    history: list of {role: 'user'|'assistant', content: str}
    """
    context = _format_context(report_text, retrieved)
    if not SETTINGS.claude_available:
        yield from _mock_chat(history, retrieved)
        return

    # The stable base system prompt is cached; the per-turn KPI context rides in
    # a second (uncached) system block so the cached prefix stays byte-stable.
    messages = list(history)

    try:
        client = _client()
        with client.messages.stream(
            model=SETTINGS.claude_model,
            max_tokens=4096,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=[
                {"type": "text", "text": SYSTEM_PROMPT,
                 "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": context},
            ],
            messages=messages,
        ) as stream:
            for text in stream.text_stream:
                yield text
    except Exception as e:  # network/auth/etc — don't break the UI
        yield f"\n\n_(Claude call failed: {e}. Showing grounded fallback.)_\n\n"
        yield from _mock_chat(history, retrieved)


# ── SME stakeholder report ───────────────────────────────────────────
def generate_sme_report(report_text: str, scenario: str) -> str:
    """Return the full SME report text (the 'HANA Checklist Report' email body)."""
    prompt = (
        "Write the daily SAP HANA Unified Monitoring stakeholder report (the "
        "'HANA Checklist Report') based strictly on the consolidated KPI data below.\n\n"
        "Structure:\n"
        "1. Executive summary (2-3 sentences: overall health, headline risks).\n"
        "2. RAG status table summary (counts + the categories driving amber/red).\n"
        "3. Active issues — for each AMBER/RED KPI: what it is, current vs threshold, "
        "business impact, and the recommended action.\n"
        "4. Trend watch — anything drifting toward a threshold.\n"
        "5. Recommended actions for the next shift (prioritised).\n\n"
        f"Scenario label: {scenario}\n\n=== DATA ===\n{report_text}"
    )
    if not SETTINGS.claude_available:
        return _mock_report(report_text, scenario)
    try:
        client = _client()
        with client.messages.stream(
            model=SETTINGS.claude_model,
            max_tokens=4096,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            msg = stream.get_final_message()
        return "".join(b.text for b in msg.content if b.type == "text")
    except Exception as e:
        return _mock_report(report_text, scenario) + f"\n\n_(Live Claude unavailable: {e})_"


# ── Trend narration ──────────────────────────────────────────────────
def narrate_trends(summaries: list[dict], days: int) -> str:
    if not summaries:
        return "No trend data available."
    payload = "\n".join(
        f"- {s['name']}: latest {s['latest']}{s['unit']}, avg {s['avg']}, "
        f"delta {s['delta']} ({s['direction']}), {s['pct_time_in_breach']}% time in breach"
        for s in summaries
    )
    prompt = (
        f"Analyse these {days}-day SAP HANA KPI trends and produce a short briefing: "
        "which KPIs are degrading, which are stable, and what to watch. Be specific "
        f"and quantitative. Flag anything trending toward its threshold.\n\n{payload}"
    )
    if not SETTINGS.claude_available:
        return _mock_trends(summaries, days)
    try:
        client = _client()
        with client.messages.stream(
            model=SETTINGS.claude_model,
            max_tokens=2048,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            msg = stream.get_final_message()
        return "".join(b.text for b in msg.content if b.type == "text")
    except Exception as e:
        return _mock_trends(summaries, days) + f"\n\n_(Live Claude unavailable: {e})_"


# ── Remediation planner (Claude tool use, human-in-the-loop) ─────────
PLANNER_SYSTEM = """You are the SAP HANA remediation planner. You are given the active \
AMBER/RED KPI breaches. For each breach, call the single best-matching remediation tool \
with its `target` (the KPI key) and a one-line `justification` citing the value vs its \
threshold. Call a tool ONLY for KPIs that are actually in AMBER or RED — never for GREEN \
KPIs. Do not call the same tool twice for the same target. You are proposing actions for \
human approval; you are not executing them."""


def propose_remediations(report_text: str, breaches: list[dict]) -> list[dict]:
    """Return proposed actions: [{name, target, justification, source}].

    Uses Claude tool-use to choose tools; the harness (UI) gates + executes them.
    Falls back to a deterministic KPI→action mapping with no key / in MOCK_MODE.
    """
    if not breaches:
        return []
    if not SETTINGS.claude_available:
        return _mock_proposals(breaches)

    breach_lines = "\n".join(
        f"- {b['rag']} {b['name']} (key={b['key']}) = {b['value']} {b['unit']}"
        for b in breaches
    )
    prompt = ("Active breaches — propose remediation tool calls for each:\n\n"
              f"{breach_lines}\n\n=== Consolidated report ===\n{report_text}")
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=SETTINGS.anthropic_api_key)
        resp = client.messages.create(
            model=SETTINGS.claude_model,
            max_tokens=2048,
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=PLANNER_SYSTEM,
            tools=tool_specs(),
            messages=[{"role": "user", "content": prompt}],
        )
        proposals = []
        for block in resp.content:
            if block.type == "tool_use" and block.name in ACTION_BY_NAME:
                inp = block.input or {}
                proposals.append(
                    {
                        "name": block.name,
                        "target": inp.get("target", ""),
                        "justification": inp.get("justification", ""),
                        "source": "claude",
                    }
                )
        return proposals or _mock_proposals(breaches)
    except Exception:
        return _mock_proposals(breaches)


def _mock_proposals(breaches: list[dict]) -> list[dict]:
    seen, out = set(), []
    for b in breaches:
        for action in actions_for_kpi(b["key"]):
            sig = (action.name, b["key"])
            if sig in seen:
                continue
            seen.add(sig)
            out.append(
                {
                    "name": action.name,
                    "target": b["key"],
                    "justification": f"{b['name']} at {b['value']} {b['unit']} "
                    f"({b['rag']}) breaches threshold.",
                    "source": "rule",
                }
            )
            break  # one action per breach
    return out


# ── Deterministic fallbacks (MOCK_MODE / no keys) ────────────────────
def _mock_chat(history: list[dict], retrieved: list[dict]) -> Iterator[str]:
    q = history[-1]["content"] if history else ""
    reds = [d for d in retrieved if d.get("rag") == "RED"]
    ambers = [d for d in retrieved if d.get("rag") == "AMBER"]
    yield f"**[Demo mode — grounded template]** Regarding: _{q}_\n\n"
    if reds:
        yield "Top RED items right now:\n"
        for d in reds[:3]:
            yield f"- **{d['title']}** — {d['text']}\n"
    if ambers:
        yield "\nAMBER (watch / pre-empt):\n"
        for d in ambers[:3]:
            yield f"- **{d['title']}** — {d['text']}\n"
    if not reds and not ambers:
        yield ("All retrieved KPIs are GREEN. No action required; continue scheduled "
               "checklist monitoring.\n")
    yield ("\n_Add an ANTHROPIC_API_KEY to enable full Claude reasoning over this "
           "context._")


def _mock_report(report_text: str, scenario: str) -> str:
    head = report_text.splitlines()[:4]
    breach_lines = [l for l in report_text.splitlines() if l.startswith("- [RED]") or l.startswith("- [AMBER]")]
    body = [
        "# SAP HANA Unified Monitoring — HANA Checklist Report (Demo Template)",
        "",
        "## 1. Executive summary",
        f"Scenario **{scenario}**. " + (head[2] if len(head) > 2 else ""),
        (head[3] if len(head) > 3 else ""),
        "",
        "## 2. Active issues",
    ]
    body += breach_lines or ["- None — all KPIs within thresholds."]
    body += [
        "",
        "## 3. Recommended actions for next shift",
        "- Work RED items first using the runbook guidance in the consolidated report.",
        "- Pre-empt AMBER items trending toward red.",
        "- Re-run the consolidation after remediation and re-issue this report.",
        "",
        "_Add an ANTHROPIC_API_KEY to generate the full Claude-authored report._",
    ]
    return "\n".join(body)


def _mock_trends(summaries: list[dict], days: int) -> str:
    worsening = [s for s in summaries if s["worsening"]]
    stable = [s for s in summaries if not s["worsening"]]
    out = [f"**[Demo mode] {days}-day trend briefing**", ""]
    if worsening:
        out.append("**Degrading:**")
        out += [f"- {s['name']}: {s['direction']} by {abs(s['delta'])}{s['unit']} "
                f"(now {s['latest']}{s['unit']}, {s['pct_time_in_breach']}% in breach)"
                for s in worsening]
    if stable:
        out.append("\n**Stable / improving:**")
        out += [f"- {s['name']}: {s['direction']}, avg {s['avg']}{s['unit']}" for s in stable[:6]]
    out.append("\n_Add an ANTHROPIC_API_KEY for full Claude trend analysis._")
    return "\n".join(out)
