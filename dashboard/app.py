"""
dashboard/app.py
A web page that shows the incidents in a clean, easy-to-read way.

How to run (from the incident-detector folder):
    streamlit run dashboard/app.py
"""

import json
import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config" / "config.json").read_text())
DB_PATH = ROOT / CONFIG["database"]

SEVERITY_ICON = {"High": "🔴", "Medium": "🟠", "Low": "🟡"}
SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}

st.set_page_config(page_title="Incident Dashboard", page_icon="🚨", layout="wide")


def load_incidents():
    """Read all incidents from the database into a table."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    with sqlite3.connect(DB_PATH) as conn:
        data = pd.read_sql("SELECT * FROM incidents", conn)
    data["rank"] = data["severity"].map(SEVERITY_ORDER)
    return data.sort_values(["rank", "last_seen"], ascending=[True, False])


def show_card(row):
    """One incident, written for a person to read."""
    icon = SEVERITY_ICON.get(row["severity"], "⚪")
    times = "time" if row["count"] == 1 else "times"
    title = f"{icon} {row['incident_type']} — {row['severity']} — seen {row['count']} {times}"
    with st.expander(title, expanded=row["severity"] == "High"):
        st.markdown(f"**What happened:** {row['message']}")
        st.markdown(f"**What it means:** {row['explanation']}")
        st.markdown(f"**What to do:** {row['action']}")
        st.caption(f"First seen: {row['first_seen']}  ·  Last seen: {row['last_seen']}")


def render():
    data = load_incidents()

    if data.empty:
        st.info("No incidents yet. Run the simulator and the monitor, then refresh.")
        return

    # --- Summary numbers ---
    high = data[data["severity"] == "High"]
    medium = data[data["severity"] == "Medium"]
    low = data[data["severity"] == "Low"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Incidents", len(data))
    col2.metric("🔴 High", len(high))
    col3.metric("🟠 Medium", len(medium))
    col4.metric("🟡 Low", len(low))

    st.divider()

    # --- Filters ---
    left, right = st.columns(2)
    chosen_severity = left.multiselect(
        "Severity", ["High", "Medium", "Low"], default=["High", "Medium", "Low"]
    )
    types = sorted(data["incident_type"].unique())
    chosen_types = right.multiselect("Incident type", types, default=types)

    shown = data[data["severity"].isin(chosen_severity) & data["incident_type"].isin(chosen_types)]

    # --- Incident cards (most serious first) ---
    st.subheader(f"Incidents ({len(shown)})")
    if shown.empty:
        st.write("Nothing matches these filters.")
    for _, row in shown.iterrows():
        show_card(row)

    st.divider()

    # --- Chart + full table ---
    st.subheader("How often each problem happened")
    counts = shown.groupby("incident_type", as_index=False)["count"].sum()
    chart = (
        alt.Chart(counts)
        .mark_bar()
        .encode(
            x=alt.X("count:Q", title="Times seen"),
            y=alt.Y("incident_type:N", sort="-x", title=None,
                    axis=alt.Axis(labelLimit=300)),
            tooltip=["incident_type", "count"],
        )
    )
    st.altair_chart(chart, use_container_width=True)

    with st.expander("Show all incidents as a table"):
        table = shown[
            ["id", "severity", "incident_type", "count", "first_seen", "last_seen", "message"]
        ].rename(columns={
            "id": "ID", "severity": "Severity", "incident_type": "Incident",
            "count": "Times seen", "first_seen": "First seen",
            "last_seen": "Last seen", "message": "Message",
        })
        st.dataframe(table, hide_index=True, use_container_width=True)


# --- Page ---
st.title("🚨 Incident Dashboard")
st.caption("Problems found in the application logs, most serious first.")

auto = st.toggle("Refresh by itself every 10 seconds", value=True)
if st.button("Refresh now"):
    st.rerun()

st.fragment(run_every=10 if auto else None)(render)()
