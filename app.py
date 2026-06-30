"""
Srikara Hospitals — KPI Dashboard
----------------------------------
Reads live data directly from a public Google Sheet and renders an
interactive Streamlit dashboard built around the "Particulars" KPIs.

Data source:
https://docs.google.com/spreadsheets/d/1dMdKb7zD4XMGyfYmRoApmXwQZee_fOwUZQTcwZb_TKY/edit?usp=sharing
"""

import re
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
SHEET_ID = "1dMdKb7zD4XMGyfYmRoApmXwQZee_fOwUZQTcwZb_TKY"
# If your sheet has more than one tab and the data isn't on the first tab,
# replace GID below with that tab's gid (find it in the sheet URL after #gid=).
GID = "0"
CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID}"

st.set_page_config(
    page_title="Srikara Hospitals — KPI Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------
# DATA LOADING
# ----------------------------------------------------------------------
@st.cache_data(ttl=300, show_spinner="Fetching latest data from Google Sheets...")
def load_data(url: str) -> pd.DataFrame:
    df = pd.read_csv(url)

    # Standardize column names (strip stray spaces, e.g. "Particulars ")
    df.columns = [c.strip() for c in df.columns]

    expected_cols = ["Sl.No", "Department", "Particulars", "Today", "MTD",
                      "Target", "Last Month", "Projection"]
    # Keep only columns that exist (defensive, in case sheet changes slightly)
    df = df[[c for c in expected_cols if c in df.columns]]

    # Drop fully blank separator rows
    df = df.dropna(subset=["Particulars"])
    df = df[df["Particulars"].astype(str).str.strip() != ""]

    # Forward-fill department for any blank cells within a block
    df["Department"] = df["Department"].ffill()

    def clean_numeric(series: pd.Series) -> pd.Series:
        """Strip %, ₹, commas, spaces and convert to float."""
        return (
            series.astype(str)
            .str.replace("₹", "", regex=False)
            .str.replace(",", "", regex=False)
            .str.replace("%", "", regex=False)
            .str.strip()
            .replace({"": np.nan, "nan": np.nan})
            .astype(float)
        )

    for col in ["Today", "MTD", "Target", "Last Month", "Projection"]:
        if col in df.columns:
            df[col] = clean_numeric(df[col])

    df = df.reset_index(drop=True)
    return df


def is_percent_kpi(name: str) -> bool:
    return "%" in name


def is_currency_kpi(name: str) -> bool:
    return "₹" in name or "revenue" in name.lower() or "collection" in name.lower() or "billed" in name.lower()


def format_value(value: float, particular: str) -> str:
    if pd.isna(value):
        return "—"
    if is_percent_kpi(particular):
        return f"{value:.1f}%"
    if is_currency_kpi(particular):
        return f"₹{value:,.0f}"
    return f"{value:,.2f}" if value % 1 else f"{value:,.0f}"


# ----------------------------------------------------------------------
# LOAD
# ----------------------------------------------------------------------
try:
    data = load_data(CSV_URL)
except Exception as e:
    st.error(
        "Could not load data from Google Sheets. Make sure the sheet's "
        "sharing setting is **'Anyone with the link → Viewer'**, then reload.\n\n"
        f"Technical detail: {e}"
    )
    st.stop()

if data.empty:
    st.warning("The sheet loaded but no KPI rows were found. Check the sheet structure.")
    st.stop()

# ----------------------------------------------------------------------
# SIDEBAR — FILTERS
# ----------------------------------------------------------------------
st.sidebar.title("🏥 Srikara Hospitals")
st.sidebar.caption("KPI Dashboard")

if st.sidebar.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()

departments = sorted(data["Department"].dropna().unique().tolist())
selected_depts = st.sidebar.multiselect(
    "Department", options=departments, default=departments
)

kpi_options = data[data["Department"].isin(selected_depts)]["Particulars"].tolist()
selected_kpis = st.sidebar.multiselect(
    "Particulars (KPI)", options=kpi_options, default=kpi_options
)

view_metric = st.sidebar.radio(
    "Primary metric to chart", ["Today", "MTD", "Target", "Last Month", "Projection"],
    index=1,
)

st.sidebar.markdown("---")
st.sidebar.caption(f"Data source: Google Sheet (`{SHEET_ID[:8]}…`)")
st.sidebar.caption("Auto-refreshes every 5 minutes, or click Refresh above.")

filtered = data[
    data["Department"].isin(selected_depts) & data["Particulars"].isin(selected_kpis)
].copy()

if filtered.empty:
    st.warning("No KPIs match the current filters.")
    st.stop()

# ----------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------
st.title("🏥 Srikara Hospitals — KPI Dashboard")
st.caption("Live data pulled directly from Google Sheets")

# ----------------------------------------------------------------------
# KPI SCORECARDS
# ----------------------------------------------------------------------
st.subheader("📌 KPI Scorecards")

filtered["Achievement %"] = np.where(
    filtered["Target"].notna() & (filtered["Target"] != 0),
    (filtered["MTD"] / filtered["Target"]) * 100,
    np.nan,
)
filtered["MoM Change %"] = np.where(
    filtered["Last Month"].notna() & (filtered["Last Month"] != 0),
    ((filtered["MTD"] - filtered["Last Month"]) / filtered["Last Month"]) * 100,
    np.nan,
)

n_cols = 4
rows = [filtered.iloc[i:i + n_cols] for i in range(0, len(filtered), n_cols)]
for row in rows:
    cols = st.columns(n_cols)
    for col, (_, kpi) in zip(cols, row.iterrows()):
        delta = None
        if pd.notna(kpi["MoM Change %"]):
            delta = f"{kpi['MoM Change %']:+.1f}% vs last month"
        col.metric(
            label=f"{kpi['Particulars']}  ·  {kpi['Department']}",
            value=format_value(kpi["MTD"], kpi["Particulars"]),
            delta=delta,
        )

st.markdown("---")

# ----------------------------------------------------------------------
# OVERVIEW: ACHIEVEMENT vs TARGET
# ----------------------------------------------------------------------
st.subheader("🎯 Achievement vs Target (MTD)")

ach_df = filtered.dropna(subset=["Achievement %"]).sort_values("Achievement %", ascending=True)
if not ach_df.empty:
    fig = px.bar(
        ach_df,
        x="Achievement %",
        y="Particulars",
        color="Department",
        orientation="h",
        text=ach_df["Achievement %"].round(1).astype(str) + "%",
        height=max(400, 28 * len(ach_df)),
    )
    fig.add_vline(x=100, line_dash="dash", line_color="red", annotation_text="Target (100%)")
    fig.update_layout(xaxis_title="Achievement (%)", yaxis_title="")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No KPIs with valid Target values to compare.")

st.markdown("---")

# ----------------------------------------------------------------------
# DEPARTMENT-WISE BREAKDOWN
# ----------------------------------------------------------------------
st.subheader(f"📊 {view_metric} by Department")

dept_summary = filtered.groupby("Department", as_index=False)[view_metric].sum()
fig2 = px.bar(
    dept_summary, x="Department", y=view_metric, color="Department", text_auto=".2s"
)
fig2.update_layout(showlegend=False)
st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ----------------------------------------------------------------------
# TREND COMPARISON: TODAY / LAST MONTH / MTD / PROJECTION
# ----------------------------------------------------------------------
st.subheader("📈 Multi-Period Comparison per KPI")

selected_kpi_for_trend = st.selectbox("Choose a KPI to inspect", filtered["Particulars"].tolist())
row = filtered[filtered["Particulars"] == selected_kpi_for_trend].iloc[0]

periods = ["Last Month", "Today", "MTD", "Target", "Projection"]
values = [row[p] for p in periods]

fig3 = go.Figure()
fig3.add_trace(go.Scatter(
    x=periods, y=values, mode="lines+markers+text",
    text=[format_value(v, selected_kpi_for_trend) for v in values],
    textposition="top center",
    line=dict(width=3),
    marker=dict(size=10),
))
fig3.update_layout(
    title=f"{selected_kpi_for_trend} ({row['Department']})",
    yaxis_title=selected_kpi_for_trend,
    height=420,
)
st.plotly_chart(fig3, use_container_width=True)

st.markdown("---")

# ----------------------------------------------------------------------
# FULL DATA TABLE
# ----------------------------------------------------------------------
st.subheader("🗂️ Full KPI Data")
display_df = filtered[["Department", "Particulars", "Today", "MTD", "Target",
                        "Last Month", "Projection", "Achievement %", "MoM Change %"]]
st.dataframe(
    display_df.style.format({
        "Today": "{:.2f}", "MTD": "{:.2f}", "Target": "{:.2f}",
        "Last Month": "{:.2f}", "Projection": "{:.2f}",
        "Achievement %": "{:.1f}%", "MoM Change %": "{:+.1f}%",
    }, na_rep="—"),
    use_container_width=True,
    height=500,
)

csv = display_df.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered data as CSV", csv, "srikara_kpi_data.csv", "text/csv")

st.caption("Built with Streamlit · Data refreshed live from Google Sheets")
