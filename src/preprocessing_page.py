"""
"Data Preprocessing" pages of the dashboard
===========================================
Four pages, one per preprocessing stage:
  1. Data Understanding      - what the raw USGS file contains
  2. Data Cleaning           - every issue found, the real rows behind it, and the decision taken
  3. Data Transformation     - type conversions and new features, with before / after effect
  4. Preprocessing Validation - checks run live on the cleaned data, plus before vs after

Counts come from report/data_quality_summary.json (written by src/data_cleaning.py);
example rows and checks are computed from data/raw_earthquake_data.csv and the cleaned
data, so nothing is typed in.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import data_cleaning as DC
import visualizations as V

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw_earthquake_data.csv"
CORE_COLUMNS = DC.CORE_COLUMNS
SHOW = ["id", "net", "time", "latitude", "longitude", "depth", "mag", "magType", "place"]
GREEN, RED, PURPLE = "#00a888", "#eb6263", "#9887ef"

COLUMN_MEANING = {
    "time": "Origin time of the event (UTC, ISO-8601 text)",
    "latitude": "Epicentre latitude (degrees)",
    "longitude": "Epicentre longitude (degrees)",
    "depth": "Hypocentre depth below sea level (km)",
    "mag": "Magnitude",
    "magType": "Method used to compute the magnitude",
    "net": "Seismic network that reported the event",
    "id": "Unique event identifier",
    "place": "Text description of the nearest place",
    "type": "Event type (earthquake, explosion, ...)",
    "status": "Reviewed by a seismologist or automatic",
}


# --------------------------------------------------------------------------- #
# Raw data and evidence (cached: the raw file is read once per session)
# --------------------------------------------------------------------------- #
@st.cache_resource(show_spinner="Reading the raw USGS file...")
def _raw() -> pd.DataFrame | None:
    return pd.read_csv(RAW_PATH, encoding="utf-8") if RAW_PATH.exists() else None


def _near_dup_mask(d: pd.DataFrame) -> pd.Series:
    """Same rule as src/data_cleaning.py: < 2 s apart and < 0.2° in lat and lon."""
    return ((d["time"].diff().dt.total_seconds().abs() < 2)
            & (d["latitude"].diff().abs() < 0.2) & (d["longitude"].diff().abs() < 0.2))


@st.cache_data(show_spinner="Finding the raw rows behind each decision...")
def raw_evidence() -> dict | None:
    raw = _raw()
    if raw is None:
        return None
    ev: dict = {"raw_dtypes": raw.dtypes.astype(str).to_dict(), "sample_raw": raw.head(1)}

    ev["non_eq"] = raw.loc[raw["type"] != "earthquake", ["type", "time", "mag", "place"]].assign(
        time=lambda x: x["time"].str[:10]).rename(columns={"time": "date"})
    ev["bad_mag"] = raw.loc[(raw["type"] == "earthquake") & ~raw["mag"].between(4.5, 10), SHOW]
    ev["neg_depth"] = raw.loc[raw["depth"] < 0, SHOW]

    mt = raw["magType"].dropna()
    vc = mt.value_counts()
    rows = []
    for key, grp in vc.groupby(vc.index.str.lower().str.strip()):
        if len(grp) > 1:
            rows.append({"Cleaned value": key,
                         "Raw spellings": " / ".join(f"{k} ({v:,})" for k, v in grp.items()),
                         "Rows merged": int(grp.sum())})
    ev["magtype"] = pd.DataFrame(rows, columns=["Cleaned value", "Raw spellings", "Rows merged"])
    ev["magtype_before"], ev["magtype_after"] = int(mt.nunique()), int(mt.str.lower().str.strip().nunique())

    d = raw[(raw["type"] == "earthquake") & raw["mag"].between(4.5, 10)].copy()
    d["time"] = pd.to_datetime(d["time"], utc=True, format="ISO8601")
    d = d.sort_values("time").reset_index(drop=True)
    pairs = []
    for i in d.index[_near_dup_mask(d)]:
        a, b = d.loc[i - 1], d.loc[i]
        keep_b = b["net"] == "us" and a["net"] != "us"
        for row, kept in ((a, not keep_b), (b, keep_b)):
            r = row[SHOW].to_dict()
            r["time"] = row["time"].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            r["action"] = "✅ kept" if kept else "❌ removed"
            pairs.append(r)
    ev["dup_pairs"] = pd.DataFrame(pairs)
    ev["dup_gaps"] = pd.DataFrame({
        "seconds": (d["time"].diff().dt.total_seconds().abs())[_near_dup_mask(d)],
        "dlat": d["latitude"].diff().abs()[_near_dup_mask(d)],
        "dlon": d["longitude"].diff().abs()[_near_dup_mask(d)]})

    # Profile of the core columns
    prof = []
    for c in CORE_COLUMNS:
        s = raw[c]
        if pd.api.types.is_numeric_dtype(s):
            rng = f"{s.min():,.3f} to {s.max():,.3f}"
        else:
            rng = f"{s.nunique():,} distinct values"
        prof.append((c, COLUMN_MEANING.get(c, ""), str(s.dtype), str(s.iloc[0]), rng))
    ev["profile"] = pd.DataFrame(prof, columns=["Column", "Meaning", "Raw type", "Example (row 1)", "Range"])
    ev["types"] = raw["type"].value_counts().rename_axis("Event type").reset_index(name="Rows")
    ev["head"] = raw.head(5)
    ev["n_missing_cells"] = int(raw.isna().sum().sum())
    ev["dtype_counts"] = raw.dtypes.astype(str).value_counts()
    return ev


# --------------------------------------------------------------------------- #
# Small layout helpers (same look as the rest of the dashboard)
# --------------------------------------------------------------------------- #
def _card(col, label: str, value: str, sub: str, accent: str) -> None:
    col.markdown(f'<div class="kpi" style="--accent:{accent}"><div class="lbl">{label}</div>'
                 f'<div class="val" title="{value}">{value}</div>'
                 f'<div class="note" title="{sub}">{sub}</div></div>', unsafe_allow_html=True)


def _decision(verdict: str, text: str, accent: str = GREEN) -> None:
    """Callout stating the decision taken and why."""
    st.markdown(f'<div style="border-left:4px solid {accent};background:rgba(0,168,136,0.08);'
                f'padding:0.75rem 1rem;border-radius:0 10px 10px 0;color:#dbe4f3;font-size:0.93rem;'
                f'margin:0.5rem 0 1.1rem 0"><b style="color:#ffffff">Decision: {verdict}.</b> {text}</div>',
                unsafe_allow_html=True)


def _assume(title: str, text: str) -> None:
    st.markdown(f'<div style="border-left:4px solid {V.MAG_ACCENT};background:rgba(251,139,36,0.08);'
                f'padding:0.75rem 1rem;border-radius:0 10px 10px 0;color:#dbe4f3;font-size:0.93rem;'
                f'margin:0.5rem 0 1.1rem 0"><b style="color:#ffffff">{title}</b> {text}</div>',
                unsafe_allow_html=True)


def _grid(d: pd.DataFrame, height: int | None = None) -> None:
    st.dataframe(d, hide_index=True, width="stretch", height=height or min(35 * len(d) + 38, 460))


def _missing_chart(qr: dict) -> go.Figure:
    total = qr["original_shape"][0]
    miss = pd.Series(qr["missing_before"]).sort_values()
    pct = miss / total * 100
    fig = go.Figure()
    for flag, name, color in ((True, "Kept (core column)", V.COUNT_COLOR), (False, "Dropped (auxiliary)", "#5b6b8c")):
        idx = [i for i, c in enumerate(miss.index) if (c in CORE_COLUMNS) == flag]
        fig.add_trace(go.Bar(
            y=[miss.index[i] for i in idx], x=[pct.iloc[i] for i in idx], orientation="h", name=name,
            marker=dict(color=color, cornerradius=3), customdata=[miss.iloc[i] for i in idx],
            hovertemplate="<b>%{y}</b><br>Missing: %{customdata:,} rows (%{x:.1f}%)<extra></extra>"))
    fig.update_yaxes(categoryorder="array", categoryarray=list(miss.index))
    fig.update_xaxes(range=[0, 100], ticksuffix="%")
    return V._layout(fig, "Missing values per column in the RAW file", "% of rows missing", None, height=500)


def _dtype_chart(counts: pd.Series) -> go.Figure:
    fig = go.Figure(go.Bar(x=counts.index, y=counts.values, marker=dict(color=V.COUNT_COLOR, cornerradius=3),
                           text=counts.values, textposition="outside", cliponaxis=False,
                           textfont=dict(color=V.INK),
                           hovertemplate="<b>%{x}</b><br>%{y} columns<extra></extra>"))
    fig.update_yaxes(range=[0, counts.max() * 1.2])
    return V._layout(fig, "Columns per data type", "pandas dtype", "Number of columns", height=420, legend=False)


def _issues_chart(qr: dict) -> go.Figure:
    items = [
        ("Exact duplicate rows", qr["exact_duplicate_rows"], "removed"),
        ("Repeated event IDs", qr["duplicate_ids"], "removed"),
        ("Unparseable timestamps", qr["unparseable_timestamps"], "removed"),
        ("Missing lat/lon/depth/mag", qr["missing_core_numeric"], "removed"),
        ("Non-earthquake events", sum(qr["non_earthquake_events"].values()), "removed"),
        ("Invalid coordinates", qr["invalid_coordinates"], "removed"),
        ("Magnitude outside 4.5-10", qr["out_of_range_magnitude"], "removed"),
        ("Same quake from 2 networks", qr["cross_network_duplicates"], "removed"),
        ("Negative depth → set to 0 km", qr["negative_depths_clipped_to_zero"], "corrected"),
    ]
    d = pd.DataFrame(items, columns=["issue", "rows", "action"])
    colors = [RED if a == "removed" else GREEN for a in d["action"]]
    fig = go.Figure(go.Bar(
        y=d["issue"], x=d["rows"], orientation="h", marker=dict(color=colors, cornerradius=3),
        text=[f"{r:,} {a}" if r else "0 found ✓" for r, a in zip(d["rows"], d["action"])],
        textposition="outside", textfont=dict(color=V.INK), cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:,} rows<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, max(d["rows"].max() * 1.45, 5)])
    return V._layout(fig, "Data-quality checks: what was found and fixed", "Number of rows", None,
                     height=460, legend=False)


def _need(qr) -> bool:
    if qr is None:
        st.warning("Run `python src/data_cleaning.py` to generate the data-quality summary.")
        return False
    return True


# =========================================================================== #
# 1. Data Understanding
# =========================================================================== #
def render_understanding(df_all: pd.DataFrame, qr: dict | None, section, note, chart) -> None:
    if not _need(qr):
        return
    ev = raw_evidence()
    n_raw, c_raw = qr["original_shape"]
    miss_cols = sum(1 for v in qr["missing_before"].values() if v > 0)
    c = st.columns(4)
    _card(c[0], "Rows (raw)", f"{n_raw:,}", "one row = one seismic event", V.COUNT_COLOR)
    _card(c[1], "Columns", f"{c_raw}", f"{len(CORE_COLUMNS)} used + {c_raw - len(CORE_COLUMNS)} auxiliary",
          PURPLE)
    _card(c[2], "Missing cells", f"{sum(qr['missing_before'].values()):,}",
          f"in {miss_cols} columns, all auxiliary", V.MAG_ACCENT)
    _card(c[3], "Exact duplicate rows", f"{qr['exact_duplicate_rows']:,}",
          f"but {qr['cross_network_duplicates']} same-quake repeats", RED)
    st.write("")
    if ev is None:
        st.info("Raw file not found, so the raw-data tables cannot be shown.")
        return

    section("1", "Data types")
    col1, col2 = st.columns([1, 1.2])
    with col1:
        _grid(pd.DataFrame([(k, v, "core" if k in CORE_COLUMNS else "auxiliary")
                            for k, v in ev["raw_dtypes"].items()], columns=["column", "dtype", "role"]), height=420)
    with col2, st.container(border=True):
        chart(_dtype_chart(ev["dtype_counts"]))
    note("<code>time</code> arrives as <b>text</b>, so it must be parsed before any time analysis "
         "(see Data Transformation).")

    section("2", "Missing values per column")
    with st.container(border=True):
        chart(_missing_chart(qr))
    note("The 11 core columns have <b>no missing values</b>. Every gap is in network-quality metadata "
         "(station counts, error estimates).")

    section("3", "What each core column holds")
    _grid(ev["profile"])

    section("4", "Event types in the raw file")
    col1, col2 = st.columns([1, 1.6])
    with col1:
        _grid(ev["types"])
    with col2:
        note(f"The catalogue is not only earthquakes: <b>{sum(qr['non_earthquake_events'].values())}</b> rows "
             "are volcanic eruptions, explosions, landslides and similar. The project studies tectonic "
             "earthquakes, so these are handled in Data Cleaning.")
        st.caption(f"Time span: {qr['time_range'][0][:10]} → {qr['time_range'][1][:10]} (UTC). "
                   "Scope: global events of magnitude 4.5 or more.")

    section("5", "First rows of the raw file")
    _grid(ev["head"])


# =========================================================================== #
# 2. Data Cleaning
# =========================================================================== #
def render_cleaning(df_all: pd.DataFrame, qr: dict | None, section, note, chart) -> None:
    if not _need(qr):
        return
    ev = raw_evidence()
    n_raw, n_clean = qr["original_shape"][0], qr["cleaned_shape"][0]
    nee = sum(qr["non_earthquake_events"].values())
    c = st.columns(4)
    _card(c[0], "Rows removed", f"{n_raw - n_clean:,}", f"{n_raw:,} → {n_clean:,}", RED)
    _card(c[1], "Cross-network duplicates", f"{qr['cross_network_duplicates']:,}",
          "same quake, two networks", RED)
    _card(c[2], "Non-earthquake events", f"{nee:,}", "volcanic, explosions, ...", V.MAG_ACCENT)
    _card(c[3], "Values corrected", f"{qr['negative_depths_clipped_to_zero']:,}",
          "negative depths set to 0 km", GREEN)
    st.write("")
    if ev is None:
        st.info("Raw file not found, so the example rows cannot be shown.")
        return

    # ---- 1. missing values
    section("1", "Missing values")
    aux = sorted(qr["dropped_columns"].items(), key=lambda kv: -kv[1])
    col1, col2 = st.columns([1, 1.4])
    with col1:
        _grid(pd.DataFrame([(k, f"{v:.1f}%") for k, v in aux], columns=["Auxiliary column", "% missing"]))
    with col2:
        _decision("drop the auxiliary columns",
                  f"The 11 core columns have 0 missing values, so no rows need to be removed or imputed. "
                  f"The {len(aux)} auxiliary columns (up to {aux[0][1]:.0f}% missing) hold network-quality "
                  "metadata that no analysis uses, so they are dropped. If a future download had a missing "
                  "location or magnitude, that row would be dropped (inventing a location would fabricate "
                  "data) and missing text would be filled with <code>'Unknown'</code>.")

    # ---- 2. duplicates
    section("2", "Duplicate records")
    st.markdown(f"**The {qr['cross_network_duplicates']} cross-network duplicate pairs** "
                "(each pair is one earthquake reported under two IDs):")
    _grid(ev["dup_pairs"][["action"] + SHOW], height=35 * len(ev["dup_pairs"]) + 38)
    g = ev["dup_gaps"]
    _decision("remove the second report",
              f"There are {qr['exact_duplicate_rows']} identical rows and {qr['duplicate_ids']} repeated IDs, "
              f"but {qr['cross_network_duplicates']} earthquakes were reported by two networks under different "
              f"IDs. Within each pair the times differ by at most {g['seconds'].max():.1f} s and the positions by "
              f"at most {max(g['dlat'].max(), g['dlon'].max()):.2f}°. Two separate M4.5+ quakes that close "
              "together is practically impossible, so each pair is one event. Keeping both would over-count "
              "that quake in yearly counts and hotspot totals. The official USGS <code>us</code> solution is "
              f"kept, so {qr['cross_network_duplicates']} rows are removed.", RED)

    # ---- 3. non-earthquakes
    section("3", "Non-earthquake events")
    col1, col2 = st.columns([1.4, 1])
    with col1:
        _grid(ev["non_eq"], height=300)
    with col2:
        _grid(pd.DataFrame(list(qr["non_earthquake_events"].items()), columns=["type", "rows"]))
    _decision("remove",
              f"The project studies tectonic earthquakes. The {nee} volcanic eruptions, explosions, "
              "landslides, rock bursts and mine collapses have different causes and would distort depth and "
              "magnitude patterns.", RED)

    # ---- 4. invalid magnitude
    section("4", "Magnitude outside the catalogue range")
    _grid(ev["bad_mag"])
    _decision("remove",
              f"{qr['out_of_range_magnitude']} event has a magnitude below 4.5. USGS revised it after it matched "
              "the download query (M ≥ 4.5), so it is outside the scope of the dataset.", RED)

    # ---- 5. negative depth
    section("5", "Negative depths")
    _grid(ev["neg_depth"], height=min(35 * len(ev["neg_depth"]) + 38, 460))
    _decision("correct to 0 km",
              f"{qr['negative_depths_clipped_to_zero']} depths are slightly negative. USGS documents that this "
              "means the hypocentre is just above the sea-level reference, so it is a real event, not an "
              "error. The depth is set to 0 km instead of deleting the row, and the change is recorded in the "
              f"<code>depth_adjusted</code> column. No depth was deeper than {DC.MAX_VALID_DEPTH} km "
              f"({qr['depth_above_800km_removed']} removed).")

    # ---- 6. inconsistent text
    section("6", "Inconsistent spelling")
    col1, col2 = st.columns([1.4, 1])
    with col1:
        _grid(ev["magtype"])
    with col2:
        _decision("standardise",
                  f"<code>magType</code> had {ev['magtype_before']} spellings for {ev['magtype_after']} real "
                  "types (e.g. <code>Md</code> and <code>md</code>). Values are lower-cased and trimmed so each "
                  "type is counted once. Place names are trimmed too.")

    # ---- 7. log
    section("7", "Cleaning steps in order")
    with st.container(border=True):
        chart(_issues_chart(qr))
    _grid(pd.DataFrame([(f"{k}. {x['step']}", f"{x['rows_before']:,}", f"{x['rows_after']:,}",
                         x["rows_removed"], x["detail"]) for k, x in enumerate(qr["steps"], 1)],
                       columns=["Step", "Rows before", "Rows after", "Removed", "Detail"]))
    note("The full log is also saved as <code>report/data_quality_report.md</code>. Re-running "
         "<code>python src/data_cleaning.py</code> reproduces every number on this page.")


# =========================================================================== #
# 3. Data Transformation
# =========================================================================== #
def _hist(fig, x, row, col, color, nbins=None, xbins=None):
    fig.add_trace(go.Histogram(x=x, nbinsx=nbins, xbins=xbins, marker=dict(color=color),
                               hovertemplate="%{x}<br>%{y:,} events<extra></extra>"), row=row, col=col)


def _cat_bar(fig, s: pd.Series, row, col, color):
    vc = s.value_counts().reindex(s.cat.categories)
    fig.add_trace(go.Bar(x=[l.split(" (")[0] for l in vc.index], y=vc.values, marker=dict(color=color),
                         customdata=vc.index, hovertemplate="%{customdata}<br>%{y:,} events<extra></extra>"),
                  row=row, col=col)


def _effect_figure(df: pd.DataFrame) -> tuple[go.Figure, go.Figure]:
    f1 = make_subplots(rows=1, cols=3, horizontal_spacing=0.08,
                       subplot_titles=("Raw magnitude", "mag_category", "log10(energy_joules)"))
    _hist(f1, df["mag"], 1, 1, V.MAG_ACCENT, xbins=dict(start=4.45, end=9.25, size=0.1))
    _cat_bar(f1, df["mag_category"], 1, 2, V.MAG_ACCENT)
    _hist(f1, np.log10(df["energy_joules"]), 1, 3, V.MAG_ACCENT, nbins=50)
    f1 = V._layout(f1, "Magnitude before and after transformation", None, "Events", height=420, legend=False)

    f2 = make_subplots(rows=1, cols=2, horizontal_spacing=0.08,
                       subplot_titles=("Raw depth (km)", "depth_category"))
    _hist(f2, df["depth"], 1, 1, PURPLE, xbins=dict(start=0, end=710, size=10))
    _cat_bar(f2, df["depth_category"], 1, 2, PURPLE)
    f2 = V._layout(f2, "Depth before and after transformation", None, "Events", height=420, legend=False)
    for f in (f1, f2):
        f.update_annotations(font=dict(color=V.INK_2, size=13))
    return f1, f2


def render_transformation(df_all: pd.DataFrame, qr: dict | None, section, note, chart) -> None:
    if not _need(qr):
        return
    ev = raw_evidence()
    c_raw, c_clean = qr["original_shape"][1], qr["cleaned_shape"][1]
    new_cols = [col for col in df_all.columns if col not in CORE_COLUMNS]
    c = st.columns(4)
    _card(c[0], "Columns", f"{c_raw} → {c_clean}", f"{len(CORE_COLUMNS)} kept + {len(new_cols)} new", PURPLE)
    _card(c[1], "time", "text → UTC", "parsed ISO-8601 datetime", V.COUNT_COLOR)
    _card(c[2], "Categories", f"{len(DC.MAG_LABELS)} + {len(DC.DEPTH_LABELS)}", "magnitude + depth classes",
          V.MAG_ACCENT)
    _card(c[3], "Regions / zones", f"{df_all['region'].nunique():,} / {df_all['zone'].nunique()}",
          "derived from place text", GREEN)
    st.write("")

    section("1", "Data types: before → after")
    raw_t = ev["raw_dtypes"] if ev else {}
    _grid(pd.DataFrame([(col, raw_t.get(col, "- (new)"), str(df_all[col].dtype)) for col in df_all.columns],
                       columns=["Column", "Raw type", "Clean type"]), height=420)

    section("2", "New columns")
    _grid(pd.DataFrame([
        ("time (text)", "UTC datetime", "Date maths, time filters"),
        ("time", "year, month, month_name, day, hour, day_of_week, quarter, year_month, date",
         "Time-wise trends"),
        ("mag", "mag_category: Light 4.5-4.9 · Moderate 5-5.9 · Strong 6-6.9 · Major 7-7.9 · Great 8+",
         "Compare magnitude classes"),
        ("depth", "depth_category: Shallow 0-70 · Intermediate 70-300 · Deep 300-700 km",
         "Compare depth classes"),
        ("depth", "depth_adjusted (True where a negative depth was set to 0)", "Keeps the correction visible"),
        ("place (text)", f"region, zone, zone_method ({qr['zone_assignment'].get('place-name', 0):,} from place "
                         f"name, {qr['zone_assignment'].get('coordinates', 0)} from coordinates)",
         "Region / zone ranking"),
        ("mag", "energy_joules = 10^(1.5·M + 4.8)", "Energy released"),
        ("latitude", "abs_latitude, hemisphere", "Depth vs equator distance"),
    ], columns=["From", "New column(s)", "Why"]))
    _assume("Assumption about hour and weekday:",
            "USGS times are UTC, so <code>hour</code> and <code>day_of_week</code> are UTC hour and UTC "
            "weekday, not local time at the epicentre. That is correct for comparing events worldwide on one "
            "clock, but an 'hour of day' pattern should not be read as local day or night.")

    section("3", "Effect of transforming magnitude and depth")
    f1, f2 = _effect_figure(df_all)
    with st.container(border=True):
        chart(f1)
    with st.container(border=True):
        chart(f2)
    stats = pd.DataFrame({
        "mag": df_all["mag"], "depth": df_all["depth"], "energy_joules": df_all["energy_joules"],
        "log10(energy_joules)": np.log10(df_all["energy_joules"])}).agg(
        ["mean", "median", "std", "min", "max", "skew"]).T
    st.dataframe(stats.style.format("{:,.3g}"), width="stretch")
    note("Energy grows 31.6× per magnitude unit, so <code>energy_joules</code> is extremely skewed: a few great "
         "quakes hold most of the energy. On a log10 scale it is a straight rescaling of magnitude. Charts "
         "that show energy use a log axis for this reason.")

    if ev is not None:
        section("4", "One event before and after")
        rid = ev["sample_raw"]["id"].iloc[0]
        after = df_all[df_all["id"] == rid]
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Raw row** (text and numbers as downloaded)")
            r = ev["sample_raw"][["id", "time", "latitude", "longitude", "depth", "mag", "magType", "place"]].iloc[0]
            _grid(pd.DataFrame({"Raw column": r.index, "Value": [str(v) for v in r.values]}), height=320)
        with col2:
            st.markdown("**Same event after transformation**")
            show_after = ["time", "year", "month_name", "hour", "day_of_week", "mag_category",
                          "depth_category", "region", "zone", "energy_joules", "hemisphere"]
            if not after.empty:
                a = after[show_after].iloc[0]
                _grid(pd.DataFrame({"New / converted column": show_after,
                                    "Value": [str(a[c]) for c in show_after]}), height=420)

    section("5", "Place text → region → zone")
    sample = df_all.drop_duplicates("region").sample(8, random_state=1)[["place", "region", "zone", "zone_method"]]
    _grid(sample)
    st.caption(f"{qr['zone_assignment'].get('place-name', 0):,} events get their zone from the place name; "
               f"{qr['zone_assignment'].get('coordinates', 0)} with no recognisable place get it from coordinates.")


# =========================================================================== #
# 4. Preprocessing Validation
# =========================================================================== #
@st.cache_data(show_spinner="Running validation checks...")
def _validate(_df: pd.DataFrame, removed: int, neg_depths: int) -> list[tuple[str, bool, str]]:
    df = _df
    raw = _raw()
    out: list[tuple[str, bool, str]] = []

    def add(name, ok, detail):
        out.append((name, bool(ok), detail))

    miss = int(df.isna().sum().sum())
    add("No missing values", miss == 0, f"{miss} missing cells")
    add("No repeated event IDs", not df["id"].duplicated().any(), f"{int(df['id'].duplicated().sum())} repeats")
    nd = int(_near_dup_mask(df.sort_values("time")).sum())
    add("No cross-network duplicates remain", nd == 0, f"{nd} pairs < 2 s and < 0.2° apart")
    if raw is not None:
        add("Row count = raw − removed", len(raw) - removed == len(df),
            f"{len(raw):,} − {removed:,} = {len(raw) - removed:,} (clean has {len(df):,})")
    add("Only earthquakes", (df["type"] == "earthquake").all(), ", ".join(df["type"].unique()))
    add("Magnitude within 4.5-10", df["mag"].between(4.5, 10).all(),
        f"{df['mag'].min():.1f} to {df['mag'].max():.1f}")
    add(f"Depth within 0-{DC.MAX_VALID_DEPTH} km", df["depth"].between(0, DC.MAX_VALID_DEPTH).all(),
        f"{df['depth'].min():.1f} to {df['depth'].max():.1f} km")
    add("Coordinates valid", df["latitude"].between(-90, 90).all() and df["longitude"].between(-180, 180).all(),
        "lat in [-90, 90], lon in [-180, 180]")
    mt = df["magType"]
    add("magType lower-case and trimmed", (mt == mt.str.lower().str.strip()).all(), f"{mt.nunique()} types")
    adj = df["depth_adjusted"].astype(str).str.lower() == "true"
    add("depth_adjusted marks the corrected rows", adj.sum() == neg_depths and (df.loc[adj, "depth"] == 0).all(),
        f"{int(adj.sum())} flagged, all at 0 km")

    if raw is not None:
        r = raw.set_index("id").loc[df["id"]]
        t_raw = pd.to_datetime(r["time"], utc=True, format="ISO8601").values
        same = ((t_raw == df["time"].values).all()
                and np.allclose(r["latitude"].values, df["latitude"].values)
                and np.allclose(r["longitude"].values, df["longitude"].values)
                and np.allclose(r["mag"].values, df["mag"].values)
                and np.allclose(np.where(adj.values, 0, r["depth"].values), df["depth"].values)
                and (r["place"].str.strip().values == df["place"].values).all())
        add("Original values unchanged for kept rows", same,
            "time, latitude, longitude, mag, depth, place match the raw file")

    t = df["time"]
    add("Time features match time", (df["year"] == t.dt.year).all() and (df["month"] == t.dt.month).all()
        and (df["day"] == t.dt.day).all() and (df["hour"] == t.dt.hour).all(), "year, month, day, hour (UTC)")
    mc = pd.cut(df["mag"], bins=DC.MAG_BINS, labels=DC.MAG_LABELS, right=False, include_lowest=True)
    add("mag_category matches thresholds", (mc.astype(str) == df["mag_category"].astype(str)).all(),
        "4.5 / 5 / 6 / 7 / 8")
    dc = pd.cut(df["depth"], bins=DC.DEPTH_BINS, labels=DC.DEPTH_LABELS)
    add("depth_category matches thresholds", (dc.astype(str) == df["depth_category"].astype(str)).all(),
        "70 / 300 km")
    add("energy_joules = 10^(1.5·M + 4.8)",
        np.allclose(df["energy_joules"], np.power(10.0, 1.5 * df["mag"] + 4.8), rtol=1e-9), "all rows")
    add("Every event has a region and zone", df["region"].notna().all() and df["zone"].notna().all()
        and (df["zone"] != "nan").all(), f"{df['region'].nunique():,} regions, {df['zone'].nunique()} zones")
    add("Sorted by time", t.is_monotonic_increasing, f"{t.min():%Y-%m-%d} → {t.max():%Y-%m-%d}")
    return out


def render_validation(df_all: pd.DataFrame, qr: dict | None, section, note, chart) -> None:
    if not _need(qr):
        return
    n_raw, c_raw = qr["original_shape"]
    n_clean, c_clean = qr["cleaned_shape"]
    removed = sum(s["rows_removed"] for s in qr["steps"])
    checks = _validate(df_all, removed, qr["negative_depths_clipped_to_zero"])
    passed = sum(ok for _, ok, _ in checks)
    c = st.columns(4)
    _card(c[0], "Checks passed", f"{passed} / {len(checks)}", "run live on the cleaned data",
          GREEN if passed == len(checks) else RED)
    _card(c[1], "Rows", f"{n_raw:,} → {n_clean:,}", f"{removed:,} removed", V.COUNT_COLOR)
    _card(c[2], "Columns", f"{c_raw} → {c_clean}", "11 core + derived features", PURPLE)
    _card(c[3], "Missing cells", f"{sum(qr['missing_before'].values()):,} → 0", "auxiliary columns dropped",
          V.MAG_ACCENT)
    st.write("")

    section("1", "Validation checks on the cleaned dataset")
    _grid(pd.DataFrame([(n, "✅ pass" if ok else "❌ fail", d) for n, ok, d in checks],
                       columns=["Check", "Result", "Detail"]), height=35 * len(checks) + 38)
    if passed < len(checks):
        st.error("Some checks failed. Re-run `python src/data_cleaning.py` and reload.")

    section("2", "Before vs after preprocessing")
    ev = raw_evidence()
    raw = _raw()
    rows = [("Rows", f"{n_raw:,}", f"{n_clean:,}"),
            ("Columns", f"{c_raw}", f"{c_clean}"),
            ("Missing cells", f"{sum(qr['missing_before'].values()):,}", "0"),
            ("Cross-network duplicates", f"{qr['cross_network_duplicates']}", "0"),
            ("Event types", f"{raw['type'].nunique()}" if raw is not None else "-", "1 (earthquake)"),
            ("Magnitude range", f"{raw['mag'].min():.1f} - {raw['mag'].max():.1f}" if raw is not None else "-",
             f"{df_all['mag'].min():.1f} - {df_all['mag'].max():.1f}"),
            ("Depth range (km)", f"{raw['depth'].min():.1f} - {raw['depth'].max():.1f}" if raw is not None else "-",
             f"{df_all['depth'].min():.1f} - {df_all['depth'].max():.1f}"),
            ("magType values", f"{ev['magtype_before']}" if ev else "-", f"{df_all['magType'].nunique()}"),
            ("time type", "text", "UTC datetime")]
    _grid(pd.DataFrame(rows, columns=["Measure", "Raw file", "Cleaned data"]))
    note("Every check is recomputed from <code>data/cleaned_earthquake_data.csv</code> and the raw file each "
         "time the app starts. Re-running <code>python src/data_cleaning.py</code> regenerates the cleaned "
         "data and this page follows.")
