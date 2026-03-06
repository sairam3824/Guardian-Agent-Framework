from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st


st.set_page_config(page_title="Guardian Agent Dashboard", layout="wide")
st.title("Guardian Agent Dashboard")

path = os.getenv("GUARDIAN_AUDIT_PATH", "./guardian_audit.jsonl")
audit_path = Path(path)

if not audit_path.exists():
    st.warning(f"Audit log not found at {audit_path}. Set GUARDIAN_AUDIT_PATH and run Guardian with audit_path.")
    st.stop()

records: list[dict[str, object]] = []
with audit_path.open("r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        records.append(json.loads(line))

if not records:
    st.info("No events logged yet.")
    st.stop()

try:
    import pandas as pd
except Exception:
    pd = None

if pd is None:
    st.error("Install pandas to use the full dashboard: pip install -e .[dashboard]")
    st.stop()

df = pd.DataFrame(records)
if "timestamp" in df.columns:
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
if "duration_ms" not in df.columns:
    df["duration_ms"] = 0.0

all_actions = sorted(df["action"].dropna().unique().tolist()) if "action" in df.columns else []
all_stages = sorted(df["stage"].dropna().unique().tolist()) if "stage" in df.columns else []
all_rules = sorted(df["rule_name"].dropna().unique().tolist()) if "rule_name" in df.columns else []

st.sidebar.header("Filters")
action_filter = st.sidebar.multiselect("Action", options=all_actions, default=all_actions)
stage_filter = st.sidebar.multiselect("Stage", options=all_stages, default=all_stages)
rule_filter = st.sidebar.multiselect("Rule", options=all_rules, default=all_rules)
violations_only = st.sidebar.checkbox("Violations only", value=False)

filtered = df.copy()
if action_filter:
    filtered = filtered[filtered["action"].isin(action_filter)]
if stage_filter:
    filtered = filtered[filtered["stage"].isin(stage_filter)]
if rule_filter:
    filtered = filtered[filtered["rule_name"].isin(rule_filter)]
if violations_only:
    filtered = filtered[filtered["action"].isin(["warn", "block", "escalate"])]

if filtered.empty:
    st.info("No events after filtering.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total checks", int(filtered.shape[0]))
col2.metric("Blocks", int((filtered["action"] == "block").sum()))
col3.metric("Escalations", int((filtered["action"] == "escalate").sum()))
col4.metric("Avg latency (ms)", f"{filtered['duration_ms'].astype(float).mean():.2f}")

st.subheader("Action Distribution")
st.bar_chart(filtered["action"].value_counts())

st.subheader("Rule Violation Counts")
violations = filtered[filtered["action"].isin(["warn", "block", "escalate"])]
if violations.empty:
    st.caption("No violations in filtered view.")
else:
    st.bar_chart(violations["rule_name"].value_counts())

if "timestamp" in filtered.columns and filtered["timestamp"].notna().any():
    st.subheader("Checks Over Time")
    trend = (
        filtered.dropna(subset=["timestamp"])
        .set_index("timestamp")
        .resample("1min")
        .size()
        .rename("checks")
        .to_frame()
    )
    st.line_chart(trend)

st.subheader("Audit Log")
st.dataframe(
    filtered.sort_values(by="timestamp", ascending=False) if "timestamp" in filtered.columns else filtered,
    use_container_width=True,
    hide_index=True,
)
