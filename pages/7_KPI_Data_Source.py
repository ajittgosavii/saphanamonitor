"""KPI Data Source — run the workbench on your own KPI data (CSV)."""
from __future__ import annotations

import streamlit as st

from core.app_state import sidebar, uploaded_snapshot
from core.ingest import parse_uploaded, sample_csv_bytes, sample_dataframe
from core.ui import top_header

st.set_page_config(page_title="KPI Data Source", page_icon="📥", layout="wide")

sidebar()
top_header("KPI Data Source",
           "Run the workbench on synthetic data — or upload your own KPI snapshot (CSV)",
           pill="📥 Demo → Pilot")

active = uploaded_snapshot()
st.metric("Active data source", "Uploaded CSV" if active is not None else "Synthetic feed")

st.markdown(
    """
Upload a CSV of your **current KPI readings** to replace the synthetic feed across the
whole app (dashboard, Copilot, checklist, Action Center). Built-in KPIs only need
`key` + `value`; **custom** KPIs also need `amber`, `red`, and `direction`
(`high_bad` = rising is worse, `low_bad` = falling is worse).
    """
)

c1, c2 = st.columns(2)
with c1:
    st.download_button("⬇️ Download sample / template CSV", sample_csv_bytes(),
                       file_name="hana_kpi_template.csv", mime="text/csv",
                       use_container_width=True)
    st.caption(f"Schema: key, name, category, source, unit, direction, amber, red, value "
               f"· {len(sample_dataframe())} built-in KPIs pre-filled.")
with c2:
    if active is not None and st.button("↩️ Revert to synthetic feed",
                                        use_container_width=True):
        st.session_state.pop("uploaded_snapshot", None)
        st.rerun()

with st.expander("Preview the template schema"):
    st.dataframe(sample_dataframe(), hide_index=True, use_container_width=True, height=300)

st.divider()
uploaded = st.file_uploader("Upload KPI CSV", type=["csv"])
if uploaded is not None:
    try:
        snap, warnings = parse_uploaded(uploaded)
        st.success(f"Parsed {len(snap)} KPI rows.")
        for w in warnings:
            st.warning(w)
        st.dataframe(snap[["rag", "name", "category", "source", "value", "unit"]],
                     hide_index=True, use_container_width=True, height=340)
        if st.button("✅ Use this data across the app", type="primary"):
            st.session_state.uploaded_snapshot = snap
            st.success("Now active. Open the Dashboard / Copilot / Action Center.")
            st.rerun()
    except Exception as e:
        st.error(f"Could not parse CSV: {e}")

if active is not None:
    st.divider()
    st.subheader("Currently active uploaded data")
    st.dataframe(active[["rag", "name", "category", "source", "value", "unit"]],
                 hide_index=True, use_container_width=True, height=320)
