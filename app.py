"""
EarthScope - Global Earthquake Pattern and Seismic Activity Analytics
=====================================================
Run:   python -m streamlit run app.py

All KPIs, charts and findings are recomputed from the cleaned USGS dataset every
time a filter changes. Nothing is hard-coded.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import analysis as A  # noqa: E402
import visualizations as V  # noqa: E402
import about_page  # noqa: E402
import preprocessing_page  # noqa: E402

st.set_page_config(page_title="EarthScope - Global Earthquake Pattern and Seismic Activity Analytics",
                   page_icon="🌍", layout="wide", initial_sidebar_state="expanded")

# --------------------------------------------------------------------------- #
# Styling (figure-ground: dark page, lighter bordered panels, bright data)
# --------------------------------------------------------------------------- #
st.markdown(f"""
<style>
  .block-container {{ padding-top: 3.4rem; padding-bottom: 2rem; max-width: 1500px; }}
  h1, h2, h3, h4 {{ color: {V.INK}; letter-spacing: -0.01em; }}
  .es-title {{ font-size: 1.9rem; font-weight: 700; color: {V.INK}; margin: 0; }}
  .es-sub {{ color: {V.INK_2}; margin: 0.15rem 0 0.6rem 0; font-size: 0.95rem; }}
  .es-filterbar {{ background: {V.PANEL_BG}; border: 1px solid {V.GRID}; border-radius: 10px;
                  padding: 0.55rem 0.9rem; color: {V.INK_2}; font-size: 0.86rem; margin-bottom: 0.9rem; }}
  .es-filterbar b {{ color: {V.INK}; }}
  .kpi {{ background: {V.PANEL_BG}; border: 1px solid {V.GRID}; border-top: 3px solid var(--accent);
          border-radius: 10px; padding: 0.8rem 1rem 0.75rem 1rem; height: 100%; }}
  .kpi .lbl {{ color: {V.INK_2}; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; }}
  .kpi .val {{ color: {V.INK}; font-size: 1.65rem; font-weight: 700; line-height: 1.25; margin-top: 0.15rem;
               white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .kpi .note {{ color: {V.INK_2}; font-size: 0.78rem; margin-top: 0.1rem;
                white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .es-section {{ display: flex; align-items: baseline; gap: 0.6rem; margin: 0.4rem 0 0.4rem 0; }}
  .es-section .num {{ color: {V.COUNT_COLOR}; font-weight: 700; font-size: 0.85rem; letter-spacing: 0.08em; }}
  .es-section .ttl {{ color: {V.INK}; font-weight: 650; font-size: 1.15rem; }}
  .es-note {{ border-left: 3px solid {V.COUNT_COLOR}; background: rgba(51,140,237,0.07);
              padding: 0.5rem 0.8rem; border-radius: 0 8px 8px 0; color: #c9d3e3;
              font-size: 0.88rem; margin: 0.2rem 0 0.4rem 0; }}
  .es-insight {{ background: {V.PANEL_BG}; border: 1px solid {V.GRID}; border-left: 4px solid #fb8b24;
                 border-radius: 10px; padding: 0.8rem 1rem; margin-bottom: 0.75rem; }}
  .es-insight .t {{ color: {V.INK}; font-weight: 650; margin-bottom: 0.2rem; }}
  .es-insight .d {{ color: #c9d3e3; font-size: 0.92rem; }}
  .es-stat {{ font-variant-numeric: tabular-nums; }}
  .es-hero {{ background: linear-gradient(120deg, #13254a 0%, #1b2f5e 45%, #3a1f4f 100%);
              border: 1px solid {V.GRID}; border-radius: 16px; padding: 1.6rem 1.8rem 1.5rem 1.8rem;
              margin-bottom: 0.9rem; }}
  .es-hero .pills {{ display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.9rem; }}
  .es-hero .pill {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.18);
                    color: #dbe4f3; border-radius: 999px; padding: 0.18rem 0.75rem; font-size: 0.78rem;
                    font-weight: 600; letter-spacing: 0.02em; }}
  .es-hero .h {{ color: #ffffff; font-size: 2.5rem; font-weight: 800; line-height: 1.1; }}
  .es-hero .s {{ color: #c9d3e3; font-size: 1.02rem; margin-top: 0.4rem; max-width: 860px; }}
  [data-testid="stSidebarNav"] {{ padding-top: 0.6rem; }}
  [data-testid="stNavSectionHeader"] {{ color: {V.COUNT_COLOR}; font-weight: 700; letter-spacing: 0.06em;
                                         text-transform: uppercase; font-size: 0.75rem; }}
  section[data-testid="stSidebar"] {{ border-right: 1px solid {V.GRID}; }}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Data loading & filtering
# --------------------------------------------------------------------------- #
@st.cache_resource(show_spinner="Loading the cleaned USGS earthquake catalogue...")
def load_data() -> pd.DataFrame:
    return A.load_clean()


def apply_filters(df: pd.DataFrame, f: dict) -> pd.DataFrame:
    """Every filter control maps to exactly one boolean condition here."""
    m = (df["year"].between(f["years"][0], f["years"][1])
         & (df["date"] >= f["dates"][0]) & (df["date"] <= f["dates"][1])
         & df["mag"].between(f["mag"][0], f["mag"][1])
         & df["depth"].between(f["depth"][0], f["depth"][1]))
    if f["zones"]:
        m &= df["zone"].isin(f["zones"])
    if f["regions"]:
        m &= df["region"].isin(f["regions"])
    return df[m]


@st.cache_data(show_spinner="Computing statistics...", max_entries=32)
def compute(filter_key: str) -> dict:
    """All aggregations for one filter combination (cached, so switching back is instant)."""
    f = json.loads(filter_key)
    f["dates"] = [date.fromisoformat(d) for d in f["dates"]]
    d = apply_filters(load_data(), f)
    if d.empty:
        return {"n": 0}
    ys = A.yearly_stats(d)
    grid = A.hotspots(d, 2.0, 100000)
    return {
        "n": len(d),
        "kpis": A.compute_kpis(d),
        "yearly": ys,
        "trend": A.trend_test(ys),
        "mag_trend": A.trend_test(ys, "mean_mag"),
        "m6_trend": A.trend_test(ys, "m6_plus"),
        "monthly_series": A.monthly_series(d),
        "month_profile": A.monthly_profile(d),
        "weekday": A.weekday_profile(d),
        "hourly": A.hourly_profile(d),
        "hour_test": A.hour_uniformity_test(d),
        "high": A.high_activity_periods(d),
        "by_mag_year": A.yearly_by_category(d, "mag_category"),
        "by_depth_year": A.yearly_by_category(d, "depth_category"),
        "mag_bins": A.magnitude_bins(d),
        "depth_bins": A.depth_bins(d),
        "mag_table": A.category_table(d, "mag_category", A.MAG_LABELS),
        "depth_table": A.category_table(d, "depth_category", A.DEPTH_LABELS),
        "mag_common": A.most_common_magnitude_range(d),
        "box_mag_by_depth": A.box_stats(d, "mag", "depth_category", A.DEPTH_LABELS),
        "box_depth_by_mag": A.box_stats(d, "depth", "mag_category", A.MAG_LABELS),
        "box_depth_by_zone": A.box_stats(d, "depth", "zone"),
        "regions": A.region_counts(d, 15),
        "zones": A.zone_counts(d),
        "hotspots": grid.head(15),
        "hotspot_grid": grid,
        "concentration": A.hotspot_concentration(d),
        "corr_p": A.correlation_matrix(d, "pearson"),
        "corr_s": A.correlation_matrix(d, "spearman"),
        "mag_depth": A.pair_correlation(d["mag"], d["depth"]),
        "lat_depth": A.pair_correlation(d["abs_latitude"], d["depth"]),
        "year_depth": A.pair_correlation(d["year"], d["depth"]),
        "gr": A.gutenberg_richter(d),
        "kw_zone": A.depth_by_group_test(d, "zone"),
        "mag_by_depth": A.magnitude_by_depth_category(d),
        "crosstab": A.crosstab_mag_depth(d),
        "insights": A.generate_insights(d),
    }


df_all = load_data()
YEAR_MIN, YEAR_MAX = int(df_all["year"].min()), int(df_all["year"].max())
DATE_MIN, DATE_MAX = df_all["date"].min(), df_all["date"].max()
MAG_MIN, MAG_MAX = float(df_all["mag"].min()), float(df_all["mag"].max())
DEPTH_MAX = float(df_all["depth"].max())
ZONES = df_all["zone"].value_counts().index.tolist()
DEFAULTS = {"f_years": (YEAR_MIN, YEAR_MAX), "f_dates": (DATE_MIN, DATE_MAX),
            "f_mag": (MAG_MIN, MAG_MAX), "f_depth": (0.0, float(round(DEPTH_MAX + 1))),
            "f_zones": [], "f_regions": []}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def reset_filters() -> None:
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


# --------------------------------------------------------------------------- #
# Filter panel - shown at the top of EVERY page (common region)
# --------------------------------------------------------------------------- #
HEADER = st.container()  # each page writes its title here, above the filter panel
with st.expander("🎛️ **Filters** - change any of them, then press **Apply**. They apply to every page.",
                 expanded=True):
    with st.form("filters", border=False):
        r1 = st.columns(3, gap="large")
        years = r1[0].slider("Year range", YEAR_MIN, YEAR_MAX, key="f_years")
        mag = r1[1].slider("Magnitude range", MAG_MIN, MAG_MAX, step=0.1, format="%.1f", key="f_mag")
        depth = r1[2].slider("Depth range (km)", 0.0, float(round(DEPTH_MAX + 1)), step=5.0, key="f_depth")
        r2 = st.columns([1.5, 1.1, 1.4, 0.9], gap="medium", vertical_alignment="bottom")
        dates = r2[0].date_input("Date range (UTC)", min_value=DATE_MIN, max_value=DATE_MAX, key="f_dates",
                                 help="Narrow down to exact dates. Applied together with the year range.")
        zones = r2[1].multiselect("Geographical zone", ZONES, key="f_zones", placeholder="All zones")
        region_pool = df_all if not zones else df_all[df_all["zone"].isin(zones)]
        region_counts_all = region_pool["region"].value_counts()
        # Keep previously selected regions valid when the zone changes
        st.session_state["f_regions"] = [r for r in st.session_state["f_regions"]
                                         if r in region_counts_all.index]
        regions = r2[2].multiselect("Country / region", region_counts_all.index.tolist(), key="f_regions",
                                    format_func=lambda r: f"{r} ({region_counts_all[r]:,})",
                                    placeholder="All regions",
                                    help="The list shows regions of the selected zones after you press Apply.")
        with r2[3]:
            st.form_submit_button("✔ Apply filters", type="primary", width="stretch")
            st.form_submit_button("↺ Reset all", on_click=reset_filters, width="stretch")
if not isinstance(dates, (list, tuple)) or len(dates) != 2:
    st.info("Select an end date to apply the date range.")
    dates = (DATE_MIN, DATE_MAX)

filters = {"years": list(years), "dates": [str(dates[0]), str(dates[1])], "mag": list(mag),
           "depth": list(depth), "zones": sorted(zones), "regions": sorted(regions)}
filter_key = json.dumps(filters, sort_keys=True)
R = compute(filter_key)
f_parsed = dict(filters, dates=[date.fromisoformat(d) for d in filters["dates"]])
df = apply_filters(df_all, f_parsed)
export_cols = ["id", "time", "latitude", "longitude", "depth", "mag", "magType", "place",
               "region", "zone", "mag_category", "depth_category", "year", "month", "hour"]


@st.cache_data(show_spinner=False, max_entries=4)
def export_csv(key: str) -> bytes:
    f = json.loads(key)
    f["dates"] = [date.fromisoformat(d) for d in f["dates"]]
    return apply_filters(load_data(), f)[export_cols].to_csv(index=False).encode("utf-8")


with st.sidebar:
    st.markdown("### ⬇️ Export")
    # The CSV is only built when the button is clicked, so filters stay fast
    st.download_button(f"Download filtered data ({len(df):,} rows, CSV)",
                       data=lambda: export_csv(filter_key),
                       file_name="earthscope_filtered_earthquakes.csv", mime="text/csv",
                       width="stretch", disabled=df.empty)
    st.divider()
    st.caption("Data: USGS Earthquake Catalog (FDSN Event API), global events M4.5+, "
               f"{YEAR_MIN}-{YEAR_MAX}. Analytics only - EarthScope does **not** predict earthquakes.")


# --------------------------------------------------------------------------- #
# Helpers for consistent sections (proximity / continuity / closure)
# --------------------------------------------------------------------------- #
def section(num: str, title: str) -> None:
    st.markdown(f'<div class="es-section"><span class="num">{num}</span>'
                f'<span class="ttl">{title}</span></div>', unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f'<div class="es-note">💡 {text}</div>', unsafe_allow_html=True)


def chart(fig) -> None:
    st.plotly_chart(fig, theme=None, config={"displaylogo": False})


def kpi(col, label: str, value: str, sub: str, accent: str) -> None:
    col.markdown(f'<div class="kpi" style="--accent:{accent}"><div class="lbl">{label}</div>'
                 f'<div class="val" title="{value}">{value}</div>'
                 f'<div class="note" title="{sub}">{sub}</div></div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Page header + active-filter summary (shown on every page)
# --------------------------------------------------------------------------- #
active = []
if tuple(years) != (YEAR_MIN, YEAR_MAX):
    active.append(f"Years <b>{years[0]}-{years[1]}</b>")
if tuple(dates) != (DATE_MIN, DATE_MAX):
    active.append(f"Dates <b>{dates[0]} → {dates[1]}</b>")
if tuple(mag) != (MAG_MIN, MAG_MAX):
    active.append(f"Magnitude <b>{mag[0]:.1f}-{mag[1]:.1f}</b>")
if depth != DEFAULTS["f_depth"]:
    active.append(f"Depth <b>{depth[0]:.0f}-{depth[1]:.0f} km</b>")
if zones:
    active.append(f"Zones <b>{', '.join(zones)}</b>")
if regions:
    active.append(f"Regions <b>{', '.join(regions[:4])}{' …' if len(regions) > 4 else ''}</b>")
FILTER_BAR = (f'<div class="es-filterbar">Showing <b>{R["n"]:,}</b> of <b>{len(df_all):,}</b> events'
              f' &nbsp;·&nbsp; {" &nbsp;·&nbsp; ".join(active) if active else "No filters applied - full dataset"}'
              '</div>')
K = R.get("kpis")


def page_header(icon: str, title: str, subtitle: str) -> None:
    """Title + active-filter summary, placed above the filter panel."""
    with HEADER:
        st.markdown(f'<div class="es-title">{icon} {title}</div><div class="es-sub">{subtitle}</div>',
                    unsafe_allow_html=True)
        st.markdown(FILTER_BAR, unsafe_allow_html=True)


def kpi_row() -> None:
    """Six headline numbers in one row (proximity)."""
    c = st.columns(6)
    kpi(c[0], "Total events", f"{K['total_events']:,}", f"{K['start']} → {K['end']}", V.COUNT_COLOR)
    kpi(c[1], "Average magnitude", f"M {K['avg_magnitude']:.2f}", "mean of all events", V.MAG_ACCENT)
    kpi(c[2], "Maximum magnitude", f"M {K['max_magnitude']:.1f}",
        f"{K['max_mag_date']} · {K['max_mag_place']}", V.MAG_ACCENT)
    kpi(c[3], "Average depth", f"{K['avg_depth']:.1f} km", f"median {K['median_depth']:.1f} km", "#9887ef")
    kpi(c[4], "Most active year", f"{K['most_active_year']}", f"{K['most_active_year_count']:,} events",
        V.COUNT_COLOR)
    kpi(c[5], "Most active region", K["most_active_region"],
        f"{K['most_active_region_count']:,} events · zone: {K['most_active_zone']}", V.COUNT_COLOR)
    st.write("")


# =========================================================================== #
# Home dashboard
# =========================================================================== #
def page_home():
    pills = "".join(f'<span class="pill">{t}</span>' for t in [
        "Data Analytics &amp; Visualization", "USGS Earthquake Catalog",
        f"{YEAR_MIN}–{YEAR_MAX}", "Global · M4.5+", f"{len(df_all):,} cleaned records"])
    with HEADER:
        st.markdown(
            f'<div class="es-hero"><div class="pills">{pills}</div>'
            '<div class="h">🌍 EarthScope</div>'
            '<div class="s">Global Earthquake Pattern and Seismic Activity Analytics - where, when and how strongly '
            'earthquakes have occurred. Descriptive analytics, not prediction.</div></div>',
            unsafe_allow_html=True)
        st.markdown(FILTER_BAR, unsafe_allow_html=True)

    section("A", "Dashboard overview")
    kpi_row()
    m6 = int(R["yearly"]["m6_plus"].sum())
    shallow = R["depth_table"]["percent"].iloc[0]
    gr = R["gr"] or {}
    b = gr.get("b_value_mle")
    conc = R["concentration"]
    c = st.columns(4)
    kpi(c[0], "Strong events (M6+)", f"{m6:,}", f"{m6 / R['n'] * 100:.1f}% of filtered events", V.MAG_ACCENT)
    kpi(c[1], "Shallow events", f"{shallow:.1f}%", "depth 0-70 km (USGS class)", "#9887ef")
    kpi(c[2], "Gutenberg-Richter b-value", f"{b:.2f}" if b is not None else "n/a",
        "maximum-likelihood estimate", V.MAG_ACCENT)
    kpi(c[3], "Hotspot concentration", f"{conc['top10pct_cells_share']:.0f}%",
        "of events in the busiest 10% of 2° cells", V.COUNT_COLOR)
    st.write("")

    col1, col2 = st.columns([1.5, 1])
    with col1, st.container(border=True):
        chart(V.yearly_trend_line(R["yearly"], R["trend"]))
    with col2, st.container(border=True):
        chart(V.horizontal_count_bar(R["zones"], "zone", "Events by geographical zone", 450))

    section("★", "Headline findings")
    cols = st.columns(2)
    for i, item in enumerate(R["insights"][:4]):
        cols[i % 2].markdown(
            f'<div class="es-insight"><div class="t">{item["title"]}</div>'
            f'<div class="d">{item["text"]}</div></div>', unsafe_allow_html=True)

    section("→", "Explore the dashboard")
    links = [("about", "Problem, objectives, dataset source"),
             ("understanding", "Raw file size, data types, missing values, event types"),
             ("cleaning", "Duplicates, invalid and inconsistent data, with each decision"),
             ("transformation", "Type conversions, new features and their effect"),
             ("validation", "Checks on the cleaned data, before vs after"),
             ("explorer", "Satellite map linked to histograms and an event table"),
             ("temporal", "Yearly trend, seasonality and magnitude over time"),
             ("magdepth", "Histograms, classes and box plots"),
             ("geo", "World map, hotspots, top regions and zones"),
             ("corr", "Pearson / Spearman, Gutenberg-Richter, statistical tests"),
             ("insights", "Live findings and limitations"),
             ("data", "Filtered data preview and Gestalt design")]
    cols = st.columns(4)
    for i, (key, desc) in enumerate(links):
        with cols[i % 4], st.container(border=True):
            st.page_link(PAGES[key])
            st.caption(desc)

# =========================================================================== #
# About the project - problem, objectives, dataset, cleaning, techniques, tools
# =========================================================================== #
_qr_path = ROOT / "report" / "data_quality_summary.json"
_qr = json.loads(_qr_path.read_text(encoding="utf-8")) if _qr_path.exists() else None


def page_about():
    page_header('📘', 'About the Project', 'Problem, objectives, dataset, techniques and tools.')
    about_page.render(df_all, _qr, R["insights"], section, note, chart)

def page_understanding():
    page_header("🔍", "Data Understanding",
                "What the raw USGS file contains: size, data types, missing values and event types.")
    preprocessing_page.render_understanding(df_all, _qr, section, note, chart)


def page_cleaning():
    page_header("🧹", "Data Cleaning",
                "Every data-quality issue found in the raw file, the real rows behind it, and the decision taken.")
    preprocessing_page.render_cleaning(df_all, _qr, section, note, chart)


def page_transformation():
    page_header("🔄", "Data Transformation",
                "Type conversions and new features, with their effect on the data.")
    preprocessing_page.render_transformation(df_all, _qr, section, note, chart)


def page_validation():
    page_header("✅", "Preprocessing Validation",
                "Checks run on the cleaned data to confirm the preprocessing did what it claims.")
    preprocessing_page.render_validation(df_all, _qr, section, note, chart)


# =========================================================================== #
# A. Global explorer - linked map + histograms + event table
# =========================================================================== #
st.session_state.setdefault("ex_sel_version", 0)


def _clear_map_selection() -> None:
    st.session_state["ex_sel_version"] += 1  # new widget key = empty selection


def page_explorer():
    page_header('🛰', 'Global Explorer', 'Draw a box or lasso on the map: the histograms and table below follow your selection.')
    with st.container(border=True):
        cc = st.columns([1.2, 1.15, 1.9, 1.5, 1.3], vertical_alignment="bottom")
        basemap = cc[0].selectbox("Basemap", ["Satellite", "Dark streets", "Offline (no tiles)"],
                                  key="ex_basemap",
                                  help="Satellite and Dark streets load map tiles from the internet.")
        ex_color = cc[1].radio("Colour by", ["Magnitude", "Depth"], horizontal=True, key="ex_color")
        ex_n = cc[2].select_slider("Events drawn (strongest first)", [1000, 2000, 5000, 10000, 20000],
                                   value=5000, key="ex_n",
                                   help="Only the strongest N filtered events are drawn so the map stays "
                                        "readable. Charts and table below use the selection.")
        ex_mode = cc[3].radio("Map mode", ["Pan", "Box", "Lasso"], horizontal=True, key="ex_mode",
                              help="Pan: drag to move, scroll to zoom. Box / Lasso: draw on the map to "
                                   "select an area - the charts and table below then show only that area.")
        cc[4].button("✕ Clear selection", on_click=_clear_map_selection, width="stretch")

        drawn = df.nlargest(ex_n, "mag")
        color_key = "depth" if ex_color == "Depth" else "mag"
        selected_ids: list[str] = []
        if basemap == "Offline (no tiles)":
            chart(V.event_map(df, color_key, ex_n, "natural earth"))
        else:
            fig = V.satellite_event_map(drawn, color_key, height=620,
                                        basemap="satellite" if basemap == "Satellite" else "dark")
            fig.update_layout(dragmode={"Pan": "pan", "Box": "select", "Lasso": "lasso"}[ex_mode])
            event = st.plotly_chart(
                fig, theme=None, key=f"explorer_map_{st.session_state['ex_sel_version']}",
                on_select="rerun", selection_mode=("box", "lasso"),
                config={"displaylogo": False, "scrollZoom": True})
            points = (event or {}).get("selection", {}).get("points", []) if event else []
            for p in points:
                cd = p.get("customdata")
                if cd and len(cd) > 5:
                    selected_ids.append(str(cd[5]))
                elif p.get("point_index") is not None:  # fallback: map index back to drawn rows
                    selected_ids.append(str(drawn.sort_values("mag").iloc[p["point_index"]]["id"]))

        if selected_ids:
            picked = df["id"].isin(selected_ids)
            # Extend the selection from the drawn (strongest) events to ALL filtered events in the area
            in_area = A.events_in_area(df, df.loc[picked, "latitude"], df.loc[picked, "longitude"])
            sub = df[picked | in_area]
            scope = (f"<b>Map selection:</b> {len(sub):,} events in the selected area "
                     f"({picked.sum():,} of them drawn on the map)")
        else:
            sub = df
            scope = f"<b>All filtered events:</b> {len(sub):,}"
        st.markdown(
            f'<div class="es-filterbar" style="margin:0.4rem 0 0 0">{scope} &nbsp;·&nbsp; '
            f'mean M <b>{sub["mag"].mean():.2f}</b> &nbsp;·&nbsp; max M <b>{sub["mag"].max():.1f}</b>'
            f' &nbsp;·&nbsp; median depth <b>{sub["depth"].median():.0f} km</b> &nbsp;·&nbsp; '
            + ("Scroll to zoom. Set <b>Map mode</b> to Box or Lasso and draw on the map to link the charts "
               "and table below to that area."
               if basemap != "Offline (no tiles)" else
               "Offline view: hover for details; switch to a tiled basemap to select areas.")
            + "</div>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1, 1.35])
    with col1, st.container(border=True):
        chart(V.depth_histogram(A.depth_bins(sub), log=False, title="Depth", height=340))
    with col2, st.container(border=True):
        chart(V.magnitude_histogram(A.magnitude_bins(sub), log=False, title="Magnitude", height=340))
    with col3, st.container(border=True):
        st.markdown("**Events** <span style='color:#9aa7bd;font-size:0.85rem'>(newest first · click a "
                    "column header to sort)</span>", unsafe_allow_html=True)
        tbl = sub.sort_values("time", ascending=False).head(5000)
        st.dataframe(
            tbl[["time", "place", "mag", "depth"]], hide_index=True, height=290,
            column_config={
                "time": st.column_config.DatetimeColumn("Time (UTC)", format="YYYY-MM-DD HH:mm"),
                "place": st.column_config.TextColumn("Place", width="medium"),
                "mag": st.column_config.NumberColumn("Mag", format="%.1f", width="small"),
                "depth": st.column_config.NumberColumn("Depth km", format="%.0f", width="small"),
            })
        if len(sub) > len(tbl):
            st.caption(f"Showing the newest 5,000 of {len(sub):,} events. Use **Download filtered data** "
                       "for all rows.")

# =========================================================================== #
# B. Temporal analysis
# =========================================================================== #
def page_temporal():
    page_header('⏱', 'Temporal Analysis', 'How earthquake activity changes across years, months, weekdays and hours.')
    ys = R["yearly"]
    tt = R["trend"]
    section("B1", "How has yearly activity changed?")
    with st.container(border=True):
        chart(V.yearly_trend_line(ys, tt))
        hi = R["high"]["high_years"]
        low = ys.loc[ys["events"].idxmin()]
        txt = (f"Busiest year: <b>{K['most_active_year']}</b> ({K['most_active_year_count']:,} events); "
               f"quietest: <b>{int(low['year'])}</b> ({int(low['events']):,}). ")
        if not hi.empty:
            txt += ("High-activity years (more than 1 standard deviation above the mean): <b>"
                    + ", ".join(str(int(y)) for y in hi["year"]) + "</b>. ")
        if tt:
            txt += (f"Spearman trend test: rho = {tt['spearman_rho']:.2f}, {A.p_text(tt['spearman_p'])} "
                    f"({'significant' if tt['spearman_p'] < 0.05 else 'not significant'} at 5%).")
        note(txt)

    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        chart(V.yoy_change_bar(ys))
        if len(ys) > 1:
            d = ys.dropna(subset=["yoy_change_pct"])
            up, dn = d.loc[d["yoy_change_pct"].idxmax()], d.loc[d["yoy_change_pct"].idxmin()]
            note(f"Largest jump: <b>{int(up['year'])}</b> ({up['yoy_change_pct']:+.1f}%). "
                 f"Largest drop: <b>{int(dn['year'])}</b> ({dn['yoy_change_pct']:+.1f}%). "
                 "Big jumps usually follow great earthquakes with long aftershock sequences.")
    with col2, st.container(border=True):
        chart(V.stacked_area_by_category(R["by_depth_year"], "depth_category", V.DEPTH_COLORS,
                                         "Yearly events by depth class (stacked area)"))
        dt = R["depth_table"]
        note(f"Shallow events dominate every year ({dt['percent'].iloc[0]:.1f}% overall); "
             "the stacked area shows how the total is built up from each depth class.")

    section("B2", "Month-by-month activity")
    with st.container(border=True):
        chart(V.monthly_area(R["monthly_series"]))
        bm = R["high"]["busiest_months"]
        note("Spikes are aftershock sequences of large earthquakes. Busiest months: " + "; ".join(
            f"<b>{r.year_month}</b> ({r.events:,} events, largest M{r.max_mag:.1f} - {r.largest_event_place})"
            for r in bm.head(3).itertuples()) + ". Use the slider under the chart to zoom into a period.")

    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        mp = R["month_profile"]
        chart(V.month_of_year_bar(mp))
        hi_m = mp.loc[mp["events_per_day"].idxmax()]
        lo_m = mp.loc[mp["events_per_day"].idxmin()]
        note(f"Highest rate: <b>{hi_m['month_name']}</b> ({hi_m['events_per_day']:.2f}/day); lowest: "
             f"<b>{lo_m['month_name']}</b> ({lo_m['events_per_day']:.2f}/day). Monthly differences are "
             "mostly driven by which months contained big aftershock sequences - there is no known "
             "physical 'earthquake season'.")
    with col2, st.container(border=True):
        chart(V.simple_bar(R["weekday"], "day_of_week", "events", "Day-of-week pattern",
                           "Day of week (UTC)", "Number of earthquakes"))
        w = R["weekday"]["events"]
        note(f"Weekday counts differ by only {(w.max() - w.min()) / w.mean() * 100:.1f}% between the "
             "busiest and quietest day - as expected, the Earth does not follow the human calendar.")

    section("B3", "Magnitude over time")
    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        chart(V.magnitude_trend(ys, R["mag_trend"]))
        mt = R["mag_trend"]
        if mt:
            note(f"Mean magnitude changes by {mt['slope_per_year']:+.4f} per year "
                 f"(Spearman rho = {mt['spearman_rho']:.2f}, {A.p_text(mt['spearman_p'])}). "
                 "A slowly falling mean with more events overall points to better detection of smaller "
                 "quakes rather than weaker earthquakes.")
    with col2, st.container(border=True):
        chart(V.max_magnitude_bar(ys))
        top = ys.nlargest(3, "max_mag")
        note("Years with the strongest single event: " + ", ".join(
            f"<b>{int(r.year)}</b> (M{r.max_mag:.1f})" for r in top.itertuples()) + ".")

# =========================================================================== #
# C. Magnitude & depth
# =========================================================================== #
def page_magdepth():
    page_header('📊', 'Magnitude & Depth', 'How large and how deep earthquakes are.')
    section("C1", "Magnitude distribution")
    col1, col2 = st.columns([3, 2])
    with col1, st.container(border=True):
        chart(V.magnitude_histogram(R["mag_bins"]))
        mc = R["mag_common"]
        note(f"Most common range: <b>M{mc['range']}</b> ({mc['range_percent']:.1f}% of events); "
             f"single most common value M{mc['modal_value']:.1f}. On the log axis the bars fall along "
             "an almost straight line - each step up in magnitude is far rarer than the one below.")
    with col2, st.container(border=True):
        mt = R["mag_table"]
        chart(V.category_bar(mt, "mag_category", V.MAG_COLORS, "Events by magnitude class"))
        low = mt["percent"].iloc[0]
        mod = mt["percent"].iloc[1]
        high = mt["percent"].iloc[2:].sum()
        note(f"Low (Light) <b>{low:.1f}%</b> · Moderate <b>{mod:.1f}%</b> · High (M6+) <b>{high:.2f}%</b>.")

    section("C2", "Depth distribution")
    st.caption("Depth classes (USGS): Shallow 0-70 km · Intermediate 70-300 km · Deep 300-700 km.")
    col1, col2 = st.columns([3, 2])
    with col1, st.container(border=True):
        chart(V.depth_histogram(R["depth_bins"]))
        db = R["depth_bins"]
        peak = db.loc[db["events"].idxmax()]
        note(f"Most events occur at <b>{peak['bin_start']:.0f}-{peak['bin_end']:.0f} km</b>. "
             f"Mean depth {K['avg_depth']:.1f} km vs median {K['median_depth']:.1f} km → strongly "
             "right-skewed. The secondary bump near 500-600 km comes from deep subducting slabs "
             "(e.g. beneath Fiji-Tonga).")
    with col2, st.container(border=True):
        dt = R["depth_table"]
        chart(V.category_bar(dt, "depth_category", V.DEPTH_COLORS, "Events by depth class"))
        note(f"<b>{dt['percent'].iloc[0]:.1f}%</b> of events are shallow, "
             f"{dt['percent'].iloc[1]:.1f}% intermediate and {dt['percent'].iloc[2]:.1f}% deep.")

    section("C3", "Comparing categories (box plots)")
    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        bs = R["box_mag_by_depth"]
        chart(V.box_from_stats(bs, "depth_category", V.DEPTH_COLORS,
                               "Magnitude by depth class", "Magnitude"))
        if not bs.empty:
            note("Medians: " + " · ".join(f"{r.depth_category.split(' (')[0]} M{r.median:.1f}"
                                          for r in bs.itertuples()) +
                 ". The boxes overlap almost completely - depth class tells us little about magnitude. "
                 "Diamonds mark the largest event in each class.")
    with col2, st.container(border=True):
        bs2 = R["box_depth_by_mag"]
        fig = V.box_from_stats(bs2, "mag_category", V.MAG_COLORS, "Depth by magnitude class",
                               "Depth (km)")
        fig.update_yaxes(autorange="reversed")
        chart(fig)
        if not bs2.empty:
            note("Median depth per class: " + " · ".join(
                f"{r.mag_category.split(' (')[0]} {r.median:.0f} km" for r in bs2.itertuples()) +
                 ". Depth axis points downward, like the Earth.")

# =========================================================================== #
# D. Geography
# =========================================================================== #
def page_geo():
    page_header('🌍', 'Geography', 'Where earthquakes happen: maps, hotspots, regions and zones.')
    section("D1", "Interactive global earthquake map")
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1.4])
        mode = c1.radio("Map view", ["Event markers", "Hotspot grid (2°)", "Density heatmap"],
                        horizontal=True, help="Density heatmap needs an internet connection for map tiles.")
        color_by = c2.radio("Colour by", ["Magnitude", "Depth"], horizontal=True,
                            disabled=mode != "Event markers")
        max_pts = c3.select_slider("Events drawn", [1000, 2000, 4000, 8000, 15000], value=4000,
                                   disabled=mode != "Event markers",
                                   help="Only the strongest N events are drawn to keep the map readable.")
        projection = c4.selectbox("Projection", ["natural earth", "orthographic", "equirectangular"],
                                  disabled=mode == "Density heatmap",
                                  help="Orthographic = 3D globe you can drag to rotate.")
        if mode == "Event markers":
            fig = V.event_map(df, "depth" if color_by == "Depth" else "mag", max_pts, projection)
        elif mode == "Hotspot grid (2°)":
            fig = V.hotspot_grid_map(R["hotspot_grid"], 2.0)
            fig.update_geos(projection_type=projection)
        else:
            sample = df.sample(min(len(df), 60000), random_state=1) if len(df) > 60000 else df
            fig = V.density_heatmap_map(sample)
        chart(fig)
        conc = R["concentration"]
        note(f"Only <b>{conc['occupied_pct']:.1f}%</b> of 2°×2° cells on the globe recorded an event, and the "
             f"busiest 10% of those cells hold <b>{conc['top10pct_cells_share']:.1f}%</b> of all events. "
             "The events trace narrow belts - the Pacific 'Ring of Fire', the Alpine-Himalayan belt and "
             "mid-ocean ridges - which are tectonic plate boundaries. Hover any marker for details; "
             "scroll to zoom, drag to pan.")

    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        rc = R["regions"]
        chart(V.horizontal_count_bar(rc, "region", "Top 15 countries / regions by frequency", 520))
        note(f"Top 3 - {', '.join(rc['region'].head(3))} - account for "
             f"<b>{rc['percent'].head(3).sum():.1f}%</b> of events. Region = the country or area named "
             "in the USGS place description (offshore events are assigned to the nearest named area).")
    with col2, st.container(border=True):
        zc = R["zones"]
        chart(V.horizontal_count_bar(zc, "zone", "Events by geographical zone", 520))
        top_z = zc.iloc[0]
        note(f"<b>{top_z['zone']}</b> leads with {top_z['percent']:.1f}% of events. Zones were assigned "
             "from the place name (country → continent / ocean), with a latitude-longitude fallback.")

    section("D2", "Earthquake hotspots (densest 2°×2° grid cells)")
    with st.container(border=True):
        hs = R["hotspots"].copy()
        hs["Cell centre"] = hs.apply(lambda r: f"{r.cell_lat:+.0f}°, {r.cell_lon:+.0f}°", axis=1)
        st.dataframe(
            hs[["rank", "region", "Cell centre", "events", "share_pct", "mean_mag", "max_mag", "median_depth"]],
            hide_index=True,
            column_config={
                "rank": st.column_config.NumberColumn("Rank", width="small"),
                "region": "Dominant region",
                "events": st.column_config.ProgressColumn("Events", format="%d", min_value=0,
                                                          max_value=int(hs["events"].max())),
                "share_pct": st.column_config.NumberColumn("% of all", format="%.2f%%"),
                "mean_mag": st.column_config.NumberColumn("Mean M", format="%.2f"),
                "max_mag": st.column_config.NumberColumn("Max M", format="%.1f"),
                "median_depth": st.column_config.NumberColumn("Median depth (km)", format="%.0f"),
            })
        h0 = hs.iloc[0]
        note(f"The single densest cell is near <b>{h0['region']}</b> ({h0['Cell centre']}) with "
             f"{int(h0['events']):,} events. Hotspots are found with a simple, explainable method: divide the "
             "globe into 2° squares and count the events in each.")

# =========================================================================== #
# E. Correlation
# =========================================================================== #
def page_corr():
    page_header('🔗', 'Correlation', 'Relationships between magnitude, depth, location and time, with statistical tests.')
    md = R["mag_depth"]
    section("E1", "Magnitude vs depth")
    col1, col2 = st.columns([3, 2])
    with col1, st.container(border=True):
        chart(V.mag_depth_scatter(df))
    with col2, st.container(border=True):
        st.markdown("**Statistical summary - all filtered events**")
        if md:
            st.markdown(f"""
| Test | Coefficient | p-value |
|---|---:|---:|
| Pearson r (linear) | {md['pearson_r']:.3f} | {A.format_p(md['pearson_p'])} |
| Spearman ρ (rank) | {md['spearman_rho']:.3f} | {A.format_p(md['spearman_p'])} |
| R² (variance explained) | {md['r_squared'] * 100:.2f}% | |
| n | {md['n']:,} | |
""")
            note(f"Relationship: <b>{md['strength']}</b>, {md['direction']}. "
                 + ("Even though the p-value is tiny, " if md['spearman_p'] < 0.05 else "")
                 + f"depth explains only {md['r_squared'] * 100:.2f}% of magnitude variation. "
                 "With very large samples almost any non-zero correlation is 'statistically significant', "
                 "so we judge the <i>size</i> of the coefficient. Correlation never proves causation.")
            mbd = R["mag_by_depth"]
            st.markdown("**Share of M6+ events in each depth class**")
            st.dataframe(mbd.rename(columns={"depth_category": "Depth class", "events": "Events",
                                             "mean_mag": "Mean M", "median_mag": "Median M",
                                             "share_m6_plus": "% M6+"}),
                         hide_index=True,
                         column_config={"Mean M": st.column_config.NumberColumn(format="%.2f"),
                                        "% M6+": st.column_config.NumberColumn(format="%.2f%%")})
        else:
            st.info("Not enough variation in the filtered data to compute correlations.")

    section("E2", "Correlation matrix")
    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        chart(V.correlation_heatmap(R["corr_p"], "Pearson correlation matrix (linear)"))
    with col2, st.container(border=True):
        chart(V.correlation_heatmap(R["corr_s"], "Spearman correlation matrix (rank-based)"))
    cs = R["corr_s"].where(~pd.DataFrame(
        [[i >= j for j in range(len(R["corr_s"]))] for i in range(len(R["corr_s"]))],
        index=R["corr_s"].index, columns=R["corr_s"].columns)).stack().dropna()
    if not cs.empty:
        strongest = cs.abs().idxmax()
        note(f"Strongest pair: <b>{A.CORR_LABELS[strongest[0]]} vs {A.CORR_LABELS[strongest[1]]}</b> "
             f"(ρ = {cs[strongest]:.2f}, {A.describe_strength(cs[strongest])}). Red = positive (both rise "
             "together), blue = negative (one rises as the other falls), grey = no relationship. "
             "Pearson measures straight-line relationships; Spearman measures any consistently "
             "increasing/decreasing one and is less affected by the skewed depth values.")

    section("E3", "Magnitude vs frequency & depth vs geography/time")
    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        gr = R["gr"]
        if gr:
            chart(V.gutenberg_richter_plot(gr))
            note(f"log₁₀(frequency) falls in a near-perfect straight line with magnitude "
                 f"(r = {gr['r']:.3f}, R² = {gr['r_squared']:.3f}). b-value = <b>{gr['b_value_lsq']:.2f}</b> "
                 f"(least squares) / {gr['b_value_mle']:.2f} (maximum likelihood): about "
                 f"{10 ** gr['b_value_lsq']:.0f}× fewer events for every +1 magnitude. This is the "
                 "Gutenberg-Richter law; values near 1.0 are typical worldwide.")
        else:
            st.info("Need at least 50 events for the magnitude-frequency analysis.")
    with col2, st.container(border=True):
        chart(V.depth_by_zone_box(R["box_depth_by_zone"]))
        kw, ld, yd = R["kw_zone"], R["lat_depth"], R["year_depth"]
        txt = ""
        if kw:
            txt += (f"Kruskal-Wallis test across zones: H = {kw['H']:,.0f}, {A.p_text(kw['p_value'])}, "
                    f"effect size ε² = {kw['epsilon_squared']:.3f} - depth <b>does</b> differ by zone "
                    "(subduction zones host intermediate and deep quakes; ridges are shallow). ")
        if ld:
            txt += f"|Latitude| vs depth: ρ = {ld['spearman_rho']:.2f} ({ld['strength']}). "
        if yd:
            txt += f"Year vs depth: ρ = {yd['spearman_rho']:.2f} ({yd['strength']})."
        note(txt)

    with st.container(border=True):
        ct, chi = R["crosstab"]
        if chi:
            chart(V.crosstab_heatmap(ct))
            note(f"Chi-square test of independence: χ² = {chi['chi2']:,.0f}, dof = {chi['dof']}, "
                 f"{A.p_text(chi['p_value'])}, Cramér's V = <b>{chi['cramers_v']:.3f}</b> "
                 f"({A.describe_strength(chi['cramers_v'])} association). Each column sums to 100%, "
                 "so the magnitude mix of shallow, intermediate and deep events can be compared directly.")

# =========================================================================== #
# F. Insights
# =========================================================================== #
def page_insights():
    page_header('💡', 'Insights & Findings', 'Conclusions written live from the filtered data.')
    section("F", "Key findings (computed live from the filtered data)")
    st.caption("These sentences are generated from the current selection - change a filter and they update.")
    ins = R["insights"]
    col1, col2 = st.columns(2)
    for i, item in enumerate(ins):
        (col1 if i % 2 == 0 else col2).markdown(
            f'<div class="es-insight"><div class="t">{i + 1}. {item["title"]}</div>'
            f'<div class="d">{item["text"]}</div></div>', unsafe_allow_html=True)
    st.markdown("##### Limitations to keep in mind")
    st.markdown(
        "- Only events **M4.5 and above** are included (the level at which the USGS global catalogue is "
        "reasonably complete); smaller quakes are far more numerous but unevenly recorded.\n"
        "- Detection has improved since 2000, so small changes over time can reflect better instruments.\n"
        "- Aftershocks are not independent events; they inflate counts after big earthquakes.\n"
        "- Region names come from USGS place descriptions; offshore events are assigned to the nearest named area.\n"
        "- This is **descriptive analytics**. It shows where and how earthquakes have occurred; "
        "it does **not** predict future earthquakes.")

# =========================================================================== #
# Data & method
# =========================================================================== #
def page_data():
    page_header('🧾', 'Data Preview & Design', 'The filtered rows and how the design applies Gestalt principles.')
    st.caption("Dataset source and the full cleaning story are on the **📘 About the Project** page.")
    section("G1", "Filtered data preview")
    st.dataframe(df[export_cols].head(500), hide_index=True, height=300)
    st.caption(f"Showing the first 500 of {len(df):,} filtered rows. Use **Download filtered data** in the "
               "sidebar for the full table.")

    section("G2", "How the design applies Gestalt principles")
    st.markdown("""
| Principle | Where you can see it in this dashboard |
|---|---|
| **Proximity** | The KPI cards sit together in rows on the Home page; each page keeps related charts side by side (e.g. magnitude histogram next to magnitude classes; depth histogram next to depth classes). |
| **Similarity** | One colour = one meaning everywhere: **blue** = event counts, **yellow → orange → red → magenta** = magnitude (hotter = stronger), **violet** = depth (darker = deeper). The same category always has the same colour in every chart, and KPI cards share one shape and style. |
| **Continuity** | The sidebar pages follow one reading path: Project → Data Preprocessing → Explore → Analysis (time → size/depth → place → relationships) → Wrap-up (conclusions), and sections are numbered A → G; time-series charts share left-to-right year axes, and the depth axis always points downward. |
| **Closure** | Every chart sits in a bordered panel together with its interpretation note, so each question-chart-answer group is seen as one complete unit. |
| **Figure-ground** | A dark navy background with slightly lighter panels and bright data marks makes the data stand out; gridlines are faint so they stay in the background. |
| **Common region** | The sidebar groups page links under five labelled headings (Project, Data Preprocessing, Explore, Analysis, Wrap-up); all filters sit together in one bordered panel at the top of every page, separate from the results they control. |
""")


# =========================================================================== #
# Navigation: grouped pages in the sidebar
# =========================================================================== #
PAGES = {
    "home": st.Page(page_home, title="Home Dashboard", icon="🏠", url_path="home", default=True),
    "about": st.Page(page_about, title="About the Project", icon="📘", url_path="about"),
    "understanding": st.Page(page_understanding, title="Data Understanding", icon="🔍",
                             url_path="data-understanding"),
    "cleaning": st.Page(page_cleaning, title="Data Cleaning", icon="🧹", url_path="data-cleaning"),
    "transformation": st.Page(page_transformation, title="Data Transformation", icon="🔄",
                              url_path="data-transformation"),
    "validation": st.Page(page_validation, title="Preprocessing Validation", icon="✅",
                          url_path="preprocessing-validation"),
    "explorer": st.Page(page_explorer, title="Global Explorer", icon="🛰", url_path="explorer"),
    "temporal": st.Page(page_temporal, title="Temporal Analysis", icon="⏱", url_path="temporal"),
    "magdepth": st.Page(page_magdepth, title="Magnitude & Depth", icon="📊", url_path="magnitude-depth"),
    "geo": st.Page(page_geo, title="Geography", icon="🌍", url_path="geography"),
    "corr": st.Page(page_corr, title="Correlation", icon="🔗", url_path="correlation"),
    "insights": st.Page(page_insights, title="Insights & Findings", icon="💡", url_path="insights"),
    "data": st.Page(page_data, title="Data Preview & Design", icon="🧾", url_path="data"),
}
nav = st.navigation({
    "Project": [PAGES["home"], PAGES["about"]],
    "Data Preprocessing": [PAGES["understanding"], PAGES["cleaning"], PAGES["transformation"],
                           PAGES["validation"]],
    "Explore": [PAGES["explorer"]],
    "Analysis": [PAGES["temporal"], PAGES["magdepth"], PAGES["geo"], PAGES["corr"]],
    "Wrap-up": [PAGES["insights"], PAGES["data"]],
}, position="sidebar", expanded=True)

if R["n"] == 0:
    page_header("🌍", "EarthScope", "Global Earthquake Pattern and Seismic Activity Analytics")
    st.warning("No earthquakes match the current filters. Widen the ranges or press **Reset all filters**.")
    st.stop()
nav.run()
