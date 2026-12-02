"""
"Data Preprocessing" page of the dashboard
==========================================
Shows, with real rows from the raw USGS file, how the data was prepared:
missing values, duplicate records, inconsistent / invalid data and transformations.
Counts come from report/data_quality_summary.json (written by src/data_cleaning.py);
the example rows are found again in data/raw_earthquake_data.csv, so nothing is typed in.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import visualizations as V

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw_earthquake_data.csv"
CORE_COLUMNS = ["id", "time", "latitude", "longitude", "depth", "mag", "magType",
                "place", "type", "status", "net"]
SHOW = ["id", "net", "time", "latitude", "longitude", "depth", "mag", "magType", "place"]


@st.cache_data(show_spinner="Reading the raw USGS file...")
def raw_evidence() -> dict | None:
    """Find the actual raw rows behind every cleaning decision (cached, runs once)."""
    if not RAW_PATH.exists():
        return None
    raw = pd.read_csv(RAW_PATH, encoding="utf-8")
    ev: dict = {"raw_dtypes": raw.dtypes.astype(str).to_dict(), "sample_raw": raw.head(1)}

    ev["non_eq"] = raw.loc[raw["type"] != "earthquake", ["type", "time", "mag", "place"]].head(12).assign(
        time=lambda x: x["time"].str[:10]).rename(columns={"time": "date"})
    ev["bad_mag"] = raw.loc[(raw["type"] == "earthquake") & ~raw["mag"].between(4.5, 10), SHOW]
    ev["neg_depth"] = raw.loc[raw["depth"] < 0, SHOW].head(12)

    # Inconsistent spelling of the same magnitude type (e.g. 'Md' vs 'md')
    mt = raw["magType"].dropna()
    vc = mt.value_counts()
    low = vc.groupby(vc.index.str.lower().str.strip())
    rows = []
    for key, grp in low:
        if len(grp) > 1:
            rows.append({"Cleaned value": key,
                         "Raw spellings": " / ".join(f"{k} ({v:,})" for k, v in grp.items()),
                         "Rows merged": int(grp.sum())})
    ev["magtype"] = pd.DataFrame(rows, columns=["Cleaned value", "Raw spellings", "Rows merged"])
    ev["magtype_before"], ev["magtype_after"] = int(mt.nunique()), int(mt.str.lower().str.strip().nunique())

    # Same earthquake reported by two networks (same rule as src/data_cleaning.py)
    d = raw[(raw["type"] == "earthquake") & raw["mag"].between(4.5, 10)].copy()
    d["time"] = pd.to_datetime(d["time"], utc=True, format="ISO8601")
    d = d.sort_values("time").reset_index(drop=True)
    same = ((d["time"].diff().dt.total_seconds().abs() < 2)
            & (d["latitude"].diff().abs() < 0.2) & (d["longitude"].diff().abs() < 0.2))
    pairs = []
    for i in d.index[same]:
        a, b = d.loc[i - 1], d.loc[i]
        keep_b = b["net"] == "us" and a["net"] != "us"
        for row, kept in ((a, not keep_b), (b, keep_b)):
            r = row[SHOW].to_dict()
            r["time"] = row["time"].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            r["action"] = "✅ kept" if kept else "❌ removed"
            pairs.append(r)
    ev["dup_pairs"] = pd.DataFrame(pairs)
    return ev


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
    colors = ["#eb6263" if a == "removed" else "#00a888" for a in d["action"]]
    fig = go.Figure(go.Bar(
        y=d["issue"], x=d["rows"], orientation="h", marker=dict(color=colors, cornerradius=3),
        text=[f"{r:,} {a}" if r else "0 found ✓" for r, a in zip(d["rows"], d["action"])],
        textposition="outside", textfont=dict(color=V.INK), cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:,} rows<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, max(d["rows"].max() * 1.45, 5)])
    return V._layout(fig, "Data-quality checks: what was found and fixed", "Number of rows", None,
                     height=520, legend=False)


def _grid(rows, headers, widths=None, height=None) -> None:
    """Full-width data grid: never overlaps neighbouring content, scrolls if long."""
    d = pd.DataFrame(rows, columns=headers)
    cfg = {h: st.column_config.TextColumn(h, width=w) for h, w in zip(headers, widths or [])}
    st.dataframe(d, hide_index=True, width="stretch", column_config=cfg,
                 height=height or (35 * len(d) + 38))


def _card(col, label: str, value: str, sub: str, accent: str) -> None:
    col.markdown(f'<div class="kpi" style="--accent:{accent}"><div class="lbl">{label}</div>'
                 f'<div class="val" title="{value}">{value}</div>'
                 f'<div class="note" title="{sub}">{sub}</div></div>', unsafe_allow_html=True)


def _how(checked: str, found: str, did: str, why: str) -> None:
    """Same four-part explanation for every issue (similarity / closure)."""
    c = st.columns(4)
    for col, (icon, title, text, accent) in zip(c, [
            ("🔍", "What we checked", checked, V.COUNT_COLOR), ("📋", "What we found", found, V.MAG_ACCENT),
            ("🛠", "What we did", did, "#00a888"), ("💬", "Why", why, "#9887ef")]):
        col.markdown(f'<div class="kpi" style="--accent:{accent}"><div class="lbl">{icon} {title}</div>'
                     f'<div style="color:#dbe4f3;font-size:0.9rem;margin-top:0.35rem">{text}</div></div>',
                     unsafe_allow_html=True)
    st.write("")


def _grid(d: pd.DataFrame, height: int | None = None) -> None:
    st.dataframe(d, hide_index=True, width="stretch", height=height or min(35 * len(d) + 38, 460))


def render(df_all: pd.DataFrame, qr: dict | None, section, note, chart) -> None:
    if qr is None:
        st.warning("Run `python src/data_cleaning.py` to generate the data-quality summary.")
        return
    ev = raw_evidence()
    n_raw, c_raw = qr["original_shape"]
    n_clean, c_clean = qr["cleaned_shape"]
    dups = qr["exact_duplicate_rows"] + qr["duplicate_ids"] + qr["cross_network_duplicates"]
    invalid = (sum(qr["non_earthquake_events"].values()) + qr["out_of_range_magnitude"]
               + qr["invalid_coordinates"] + qr["negative_depths_clipped_to_zero"])
    core_kept = sum(1 for col in qr["missing_before"] if col in CORE_COLUMNS)

    # ------------------------------------------------------------------ summary
    c = st.columns(5)
    _card(c[0], "Raw → clean", f"{n_clean:,}", f"rows (from {n_raw:,})", "#00a888")
    _card(c[1], "Missing values left", f"{sum(qr['missing_after'].values()):,}",
          "in the clean data", V.COUNT_COLOR)
    _card(c[2], "Duplicates removed", f"{dups:,}", "same quake twice", "#eb6263")
    _card(c[3], "Inconsistent / invalid", f"{invalid:,}", "fixed or removed", V.MAG_ACCENT)
    _card(c[4], "Columns", f"{c_raw} → {c_clean}", f"+{c_clean - core_kept} new features", "#9887ef")
    st.write("")

    t1, t2, t3, t4, t5 = st.tabs(["① Missing values", "② Duplicate records", "③ Inconsistent & invalid data",
                                  "④ Transformations", "🧾 Full pipeline"])

    # ------------------------------------------------------------------ 1. missing
    with t1:
        aux_missing = {k: v for k, v in qr["dropped_columns"].items() if v > 0}
        _how("Missing values in all 22 raw columns (<code>df.isna().sum()</code>).",
             f"Core columns (time, location, depth, magnitude, place, type) had <b>0 missing</b>. "
             f"{len(aux_missing)} auxiliary columns had gaps of up to {max(aux_missing.values()):.0f}%.",
             "Dropped the 11 auxiliary measurement columns. Rows missing location or magnitude would be "
             "<b>dropped</b>; missing text would be filled with <code>'Unknown'</code>.",
             "Inventing a location or magnitude would fabricate data; the gappy columns are not used.")
        col1, col2 = st.columns([1.3, 1])
        with col1, st.container(border=True):
            chart(_missing_chart(qr))
        with col2:
            st.markdown("**Dropped auxiliary columns**")
            _grid(pd.DataFrame([(k, f"{v:.1f}%") for k, v in sorted(qr["dropped_columns"].items(), key=lambda kv: -kv[1])],
                               columns=["Column", "% missing in raw"]))
            st.caption("These hold network-quality metadata (station counts, error estimates, sources).")

    # ------------------------------------------------------------------ 2. duplicates
    with t2:
        _how("Identical rows, repeated event IDs, and the <b>same earthquake reported by two networks</b> "
             "under different IDs (&lt; 2 s apart and &lt; 0.2° apart).",
             f"{qr['exact_duplicate_rows']} identical rows, {qr['duplicate_ids']} repeated IDs, "
             f"<b>{qr['cross_network_duplicates']} cross-network duplicates</b>.",
             "Kept one record per earthquake, preferring the official USGS <code>us</code> network solution.",
             "Counting one earthquake twice would inflate counts and hotspot totals.")
        st.markdown("**The cross-network duplicate pairs found in the raw file** (each pair is one earthquake)")
        if ev is not None and not ev["dup_pairs"].empty:
            _grid(ev["dup_pairs"][["action"] + SHOW], height=35 * len(ev["dup_pairs"]) + 38)
        else:
            st.info("Raw file not found, so the example rows cannot be shown.")

    # ------------------------------------------------------------------ 3. inconsistent / invalid
    with t3:
        nee = ", ".join(f"{v} {k}" for k, v in qr["non_earthquake_events"].items())
        _how("Event type, coordinate ranges, magnitude range [4.5, 10], depth sign and depth &gt; 800 km, "
             "and inconsistent spelling of categories.",
             f"{sum(qr['non_earthquake_events'].values())} non-earthquakes ({nee}); "
             f"{qr['out_of_range_magnitude']} magnitude outside range; "
             f"{qr['negative_depths_clipped_to_zero']} negative depths; {qr['invalid_coordinates']} bad coordinates"
             + (f"; {ev['magtype_before']} magType spellings for {ev['magtype_after']} real types" if ev else "") + ".",
             "Removed non-earthquakes and the out-of-range magnitude. Set negative depths to 0 km "
             "(flag kept in <code>depth_adjusted</code>). Lower-cased <code>magType</code>, trimmed text.",
             "The project studies tectonic earthquakes ≥ M4.5. A depth of −1 km means 'just above sea "
             "level', so it is corrected, not deleted.")
        if ev is None:
            st.info("Raw file not found, so the example rows cannot be shown.")
        else:
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Non-earthquake events (removed)**")
                _grid(ev["non_eq"], height=300)
            with col2:
                st.markdown("**Negative depths (corrected to 0 km)**")
                _grid(ev["neg_depth"][["id", "depth", "mag", "place"]], height=300)
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Magnitude outside 4.5-10 (removed)**")
                _grid(ev["bad_mag"][["id", "mag", "magType", "place"]])
                st.caption("USGS revised this event's magnitude after it matched the download query.")
            with col2:
                st.markdown("**Inconsistent magType spelling (merged)**")
                _grid(ev["magtype"])

    # ------------------------------------------------------------------ 4. transformations
    with t4:
        _how("Which columns needed a different type or a derived version for the analysis.",
             "<code>time</code> was text; magnitude and depth are continuous; <code>place</code> is free text.",
             f"Converted types and added {c_clean - core_kept} new columns: time parts, categories, region / zone, "
             "energy.",
             "Makes year/month/hour trends, class comparisons and region rankings possible.")
        if ev is not None:
            dt_rows = [(c, ev["raw_dtypes"].get(c, "-"), str(df_all[c].dtype)) for c in
                       ["time", "latitude", "depth", "mag", "magType"]]
            col1, col2 = st.columns([1, 1.6])
            with col1:
                st.markdown("**Data types: before → after**")
                _grid(pd.DataFrame(dt_rows, columns=["Column", "Raw type", "Clean type"]))
            with col2:
                st.markdown("**One event before and after** (same earthquake)")
                rid = ev["sample_raw"]["id"].iloc[0]
                after = df_all[df_all["id"] == rid]
                show_after = ["time", "year", "month_name", "hour", "day_of_week", "mag", "mag_category",
                              "depth", "depth_category", "region", "zone", "energy_joules"]
                if not after.empty:
                    a = after[show_after].iloc[0]
                    _grid(pd.DataFrame({"New / converted column": show_after,
                                        "Value": [str(a[c]) for c in show_after]}), height=420)
                    st.caption(f"Raw row: time = '{ev['sample_raw']['time'].iloc[0]}' (text), "
                               f"place = '{ev['sample_raw']['place'].iloc[0]}'")
        st.markdown("**All transformations**")
        _grid(pd.DataFrame([
            ("time (text)", "UTC datetime", "Date maths, time filters"),
            ("time", "year, month, month_name, day, hour, day_of_week, quarter, year_month, date",
             "Time-wise trends"),
            ("mag", "mag_category: Light 4.5-4.9 · Moderate 5-5.9 · Strong 6-6.9 · Major 7-7.9 · Great 8+",
             "Compare magnitude classes"),
            ("depth", "depth_category: Shallow 0-70 · Intermediate 70-300 · Deep 300-700 km",
             "Compare depth classes"),
            ("place (text)", f"region, zone ({qr['zone_assignment'].get('place-name', 0):,} from place name, "
                             f"{qr['zone_assignment'].get('coordinates', 0)} from coordinates)",
             "Region / zone ranking"),
            ("mag", "energy_joules = 10^(1.5·M + 4.8)", "Energy released"),
            ("latitude", "abs_latitude, hemisphere", "Depth vs equator distance"),
        ], columns=["From", "New column(s)", "Why"]))

    # ------------------------------------------------------------------ pipeline
    with t5:
        with st.container(border=True):
            chart(_issues_chart(qr))
        st.markdown("**The 10 cleaning steps in order** (from `src/data_cleaning.py`; rows after each step)")
        _grid(pd.DataFrame([(f"{k}. {x['step']}", f"{x['rows_before']:,}", f"{x['rows_after']:,}",
                             x["rows_removed"], x["detail"]) for k, x in enumerate(qr["steps"], 1)],
                           columns=["Step", "Rows before", "Rows after", "Removed", "Detail"]))
        note("The full log is also saved as <code>report/data_quality_report.md</code>. Re-running "
             "<code>python src/data_cleaning.py</code> reproduces every number on this page.")
