# SAP HANA Unified Monitoring Copilot — Prototype

A Streamlit prototype of the **"AI-Infused Automation for Proactive HANA Monitoring"**
solution architecture, built on **Claude (reasoning) + OpenAI (embeddings)**, plus an
**Agentic-AI-vs-FTE ROI** model.

It runs end-to-end with **no API keys** (deterministic demo mode) and lights up live AI
when keys are present — so it deploys cleanly to **Streamlit Community Cloud**.

## What it implements

| Architecture stage (from the solution diagram) | Prototype |
|---|---|
| Input sources — Splunk, HANA Cockpit, BODS, CMC/SAP BI, SLT, HVR, tcVision, SDI | Synthetic multi-source KPI feed (`core/data_generator.py`, `core/kpi_catalog.py`) |
| Extraction — Power Automate / BODS · Scripts · PDFs · RPA (every 60 min) | "Re-run extraction" regenerates the consolidated snapshot |
| Process — consolidate → compare thresholds → assign RAG → report | `core/kpi_engine.py` |
| Storage — SharePoint library / list, monitoring-team comments | `core/store.py` (session state) |
| Power BI consolidated KPI view | 📊 Monitoring Dashboard |
| Copilot Agent — chat, 3/7/30/90-day trends, SME reports | 🤖 Copilot Agent (Claude + OpenAI RAG) |
| Agent acts (with human approval) — closed-loop remediation | 🛠️ Action Center (Claude tool-use + audit) |
| How agents interact & resolve — HITL vs autonomous | 🎬 Agent Flow (animated, MTTR comparison) |
| Target operating model | 🏛️ Operating Model (layered TOM + responsibility shift) |
| Stakeholder email — HANA Checklist Report | 📋 HANA Checklist Report |
| The business case | 💰 Agentic ROI (+ sensitivity) · 📐 5-Year TCO (+ Excel/PPTX export) |
| Run on your own data | 📥 KPI Data Source (CSV upload + template) |

## Dual-LLM design

- **Claude `claude-opus-4-8`** does all reasoning — chat insights, trend narration, and
  the SME stakeholder report — with adaptive thinking + high effort, streamed to the UI.
- **OpenAI `text-embedding-3-small`** embeds the consolidated KPI report into an in-memory
  vector store, so Claude's answers are retrieval-grounded in the live KPIs. Without an
  OpenAI key, retrieval falls back to keyword scoring (still grounded).

## Run locally

```bash
cd hana-monitor-agent
python -m venv .venv && . .venv/Scripts/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env          # optional: add ANTHROPIC_API_KEY / OPENAI_API_KEY
streamlit run app.py
```

Open http://localhost:8501. With no keys it runs in demo mode; add keys in `.env`
(or set `MOCK_MODE=true` to force demo mode even with keys present).

## Deploy to Streamlit Community Cloud

1. Push this folder to a GitHub repo.
2. On share.streamlit.io, point a new app at `app.py`.
3. Add `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` under **App → Settings → Secrets**
   (TOML format, e.g. `ANTHROPIC_API_KEY = "sk-ant-..."`).

## Project layout

```
app.py                      # home + architecture map
core/   config, kpi_catalog, data_generator, kpi_engine, store, app_state
agents/ claude_agent (reasoning), embeddings (OpenAI RAG)
roi/    roi_model           # Agentic AI vs L1/L1.5/L2 cost model
pages/  Monitoring Dashboard · Copilot Agent · HANA Checklist Report · Agentic ROI
```

## Notes

- All KPI data is synthetic — there is no connection to a real HANA/Splunk/BODS landscape.
- The ROI model is illustrative and fully parameterised; tune every assumption in the UI.
