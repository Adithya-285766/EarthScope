"""
"About the Project" page of the dashboard
========================================
Explains the problem, objectives, expected outcomes, dataset source, the
statistical techniques and the tools (cleaning is on the Data Preprocessing pages).
All numbers are read from report/data_quality_summary.json (written by
src/data_cleaning.py) or computed from the data - nothing is typed in by hand.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

import visualizations as V

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw_earthquake_data.csv"

USGS_SEARCH = "https://earthquake.usgs.gov/earthquakes/search/"
USGS_API = "https://earthquake.usgs.gov/fdsnws/event/1/"
EXAMPLE_QUERY = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv"
                 "&starttime=2000-01-01&endtime=2000-07-01&minmagnitude=4.5&orderby=time-asc")
ATTRIBUTES = [
    ("id", "Text", "Unique USGS event identifier"),
    ("time", "Date-time (UTC)", "When the earthquake started (origin time)"),
    ("latitude / longitude", "Decimal degrees", "Location of the epicentre on the Earth's surface"),
    ("depth", "Kilometres", "How deep below the surface the rupture started"),
    ("mag", "Number", "Magnitude - size / energy of the earthquake"),
    ("magType", "Text", "How the magnitude was measured (mb, mww, mwc, ml, ...)"),
    ("place", "Text", "Human-readable location, e.g. '98 km SSE of Perryville, Alaska'"),
    ("type", "Text", "earthquake, explosion, volcanic eruption, landslide, ..."),
    ("status, net", "Text", "Review status (reviewed / automatic) and reporting network"),
]

TECHNIQUES = [
    ("Descriptive statistics", "Mean, median, quartiles, max", "Home, box plots"),
    ("Frequency aggregation", "Counts per year, month, hour, region", "Temporal, Geography"),
    ("Z-score", "Which years are unusually active?", "Temporal"),
    ("Linear regression", "How fast do yearly counts change?", "Temporal"),
    ("Spearman trend test", "Is the trend over time significant?", "Temporal, Insights"),
    ("Histograms & box plots", "Shape and spread of magnitude & depth", "Magnitude & Depth"),
    ("2° grid hotspots", "Where is activity concentrated?", "Geography"),
    ("Pearson correlation", "Linear relationship", "Correlation"),
    ("Spearman correlation", "Monotonic relationship (skew-robust)", "Correlation"),
    ("p-value + effect size", "Is it real AND is it large?", "Correlation"),
    ("Gutenberg-Richter b-value", "How fast frequency falls with magnitude", "Correlation"),
    ("Kruskal-Wallis H-test", "Does depth differ between zones?", "Correlation"),
    ("Chi-square / Cramér's V", "Magnitude class vs depth class", "Correlation"),
]

TOOLS = [
    ("Python 3", "Whole pipeline"),
    ("requests + truststore", "Downloading from the USGS API"),
    ("pandas", "Cleaning, transforming, aggregating"),
    ("NumPy", "Bins, energy, grid cells"),
    ("SciPy", "Statistical tests, regression"),
    ("Plotly", "Interactive charts and maps"),
    ("Streamlit", "The multipage web dashboard"),
    ("Matplotlib + Seaborn", "Notebook and report figures"),
    ("Jupyter (VS Code)", "Exploratory analysis notebook"),
    ("Esri / CARTO tiles", "Satellite and street basemaps"),
]


def _card(col, label: str, value: str, sub: str, accent: str) -> None:
    col.markdown(f'<div class="kpi" style="--accent:{accent}"><div class="lbl">{label}</div>'
                 f'<div class="val" title="{value}">{value}</div>'
                 f'<div class="note" title="{sub}">{sub}</div></div>', unsafe_allow_html=True)


def _grid(rows, headers, widths=None, height=None) -> None:
    """Full-width data grid: never overlaps neighbouring content, scrolls if long."""
    d = pd.DataFrame(rows, columns=headers)
    cfg = {h: st.column_config.TextColumn(h, width=w) for h, w in zip(headers, widths or [])}
    st.dataframe(d, hide_index=True, width="stretch", column_config=cfg,
                 height=height or (35 * len(d) + 38))


def render(df_all: pd.DataFrame, qr: dict | None, insights: list[dict], section, note, chart) -> None:
    if qr is None:
        st.warning("Run `python src/data_cleaning.py` to generate the data-quality summary.")
        return
    t1, t2, t4 = st.tabs(["🎯 Overview", "🗂 Dataset", "🧪 Methods & tools"])

    # ------------------------------------------------------------------ Overview
    with t1:
        c1, c2, c3 = st.columns(3)
        with c1, st.container(border=True, height="stretch"):
            st.markdown("""
**🎯 Problem statement**

The USGS catalogue lists hundreds of thousands of earthquakes as raw rows of time, location,
magnitude and depth, which are hard to interpret.

EarthScope turns it into **clean data** and **interactive, statistically sound insights** on *where,
when, how strong and how deep* earthquakes occur.

*Descriptive analytics only, not prediction.*
""")
        with c2, st.container(border=True, height="stretch"):
            st.markdown("""
**📌 Objectives**

1. Collect authentic data from USGS.
2. Clean it (missing, duplicate, invalid records).
3. Find trends and high-activity periods.
4. Analyse magnitude, depth and location; find hotspots.
5. Measure relationships with correlation tests.
6. Build an interactive dashboard (Gestalt principles).
""")
        with c3, st.container(border=True, height="stretch"):
            st.markdown("""
**✅ Expected outcomes**

- An analysis-ready dataset + quality report.
- Yearly / monthly trends and peak periods.
- Magnitude & depth profile.
- Hotspot map and most active regions.
- Quantified relationships (p-value + effect size).
- A filterable dashboard with live findings.
""")

    # ------------------------------------------------------------------ Dataset
    with t2:
        raw_date = (datetime.fromtimestamp(RAW_PATH.stat().st_mtime).strftime("%d %b %Y")
                    if RAW_PATH.exists() else "n/a")
        start, end = qr["time_range"][0][:10], qr["time_range"][1][:10]
        reviewed = (df_all["status"] == "reviewed").mean() * 100
        c = st.columns(3)
        _card(c[0], "Source", "USGS", "ANSS ComCat catalogue", V.COUNT_COLOR)
        _card(c[1], "Raw size", f"{qr['original_shape'][0]:,}", f"rows × {qr['original_shape'][1]} columns",
              V.COUNT_COLOR)
        _card(c[2], "Time span", f"{start[:4]}–{end[:4]}", "global · magnitude ≥ 4.5", V.MAG_ACCENT)
        st.write("")
        with st.container(border=True):
            st.markdown(f"""
- **Downloaded from:** USGS FDSN Event Web Service, [{USGS_API}]({USGS_API})
  (browsable at [USGS Earthquake Catalog Search]({USGS_SEARCH})), on **{raw_date}**.
- **How:** the API returns max 20,000 events per request, so `src/data_collection.py` made
  **52 half-year requests** and joined them into `data/raw_earthquake_data.csv`.
- **Reliable:** official government catalogue; **{reviewed:.1f}%** of events are seismologist-reviewed.
- **Why M ≥ 4.5:** the global catalogue is complete from about M4.5; smaller quakes are only well
  recorded where sensor networks are dense.
""")
        st.markdown("**Attributes used for analysis**")
        _grid(ATTRIBUTES, ["Attribute", "Type / unit", "Meaning"], ["small", "small", "large"])
        st.caption(f"The other {len(qr['dropped_columns'])} raw columns are measurement-error and station "
                   "metadata that the analysis does not need.")
        st.info(
            "How the raw data was cleaned (missing values, duplicates, inconsistent data, transformations) is "
            "shown step by step on the **Data Preprocessing** pages (Understanding, Cleaning, Transformation, Validation).")

    # ------------------------------------------------------------------ Methods & tools
    with t4:
        st.markdown("**Statistical & analysis techniques**")
        _grid(TECHNIQUES, ["Technique", "Question it answers", "Page"], ["medium", "large", "medium"])
        st.markdown("**Tools & technologies**")
        _grid(TOOLS, ["Tool", "Used for"], ["medium", "large"])
        note("With ~180,000 events almost every test gives p < 0.001, so the <b>effect size</b> (ρ, R², "
             "Cramér's V) decides whether a relationship matters. Correlation is not causation.")
