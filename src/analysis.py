"""
Phases 3-7 - Analysis functions
===============================
Pure analysis code (pandas / numpy / scipy). No plotting here.
The same functions are used by:
  * notebooks/exploratory_data_analysis.ipynb
  * src/generate_report_assets.py (report figures + key findings)
  * app.py (the Streamlit dashboard - recomputed live for every filter change)

Nothing in this file contains hard-coded results: every number is computed
from whatever dataframe is passed in.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = PROJECT_ROOT / "data" / "cleaned_earthquake_data.csv"

MAG_LABELS = ["Light (4.5-4.9)", "Moderate (5.0-5.9)", "Strong (6.0-6.9)",
              "Major (7.0-7.9)", "Great (8.0+)"]
DEPTH_LABELS = ["Shallow (0-70 km)", "Intermediate (70-300 km)", "Deep (300-700 km)"]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
CORR_COLUMNS = ["mag", "depth", "latitude", "abs_latitude", "longitude", "year", "hour"]
CORR_LABELS = {"mag": "Magnitude", "depth": "Depth (km)", "latitude": "Latitude",
               "abs_latitude": "|Latitude|", "longitude": "Longitude", "year": "Year",
               "hour": "Hour (UTC)"}


# =========================================================================== #
# Loading
# =========================================================================== #
def load_clean(path: Path | str = CLEAN_PATH) -> pd.DataFrame:
    """Load the cleaned CSV and restore datetime / ordered categorical types."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run `python src/data_collection.py` then "
            "`python src/data_cleaning.py` first.")
    df = pd.read_csv(path, encoding="utf-8")
    df["time"] = pd.to_datetime(df["time"], utc=True, format="ISO8601")
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["mag_category"] = pd.Categorical(df["mag_category"], categories=MAG_LABELS, ordered=True)
    df["depth_category"] = pd.Categorical(df["depth_category"], categories=DEPTH_LABELS, ordered=True)
    df["month_name"] = pd.Categorical(df["month_name"], categories=MONTH_NAMES, ordered=True)
    df["day_of_week"] = pd.Categorical(df["day_of_week"], categories=DAY_NAMES, ordered=True)
    return df


# =========================================================================== #
# Helpers
# =========================================================================== #
def describe_strength(r: float) -> str:
    """Plain-English strength of a correlation coefficient (Cohen-style bands)."""
    a = abs(r)
    if a < 0.1:
        return "negligible"
    if a < 0.3:
        return "weak"
    if a < 0.5:
        return "moderate"
    if a < 0.7:
        return "strong"
    return "very strong"


def describe_direction(r: float) -> str:
    if abs(r) < 0.1:
        return "no clear direction"
    return "positive" if r > 0 else "negative"


def format_p(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def p_text(p: float) -> str:
    """'p < 0.001' or 'p = 0.042' - ready to drop into a sentence."""
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


# =========================================================================== #
# Overview KPIs
# =========================================================================== #
def compute_kpis(df: pd.DataFrame) -> dict:
    if df.empty:
        return {}
    biggest = df.loc[df["mag"].idxmax()]
    year_counts = df["year"].value_counts()
    region_counts = df["region"].value_counts()
    zone_counts = df["zone"].value_counts()
    return {
        "total_events": int(len(df)),
        "avg_magnitude": float(df["mag"].mean()),
        "max_magnitude": float(biggest["mag"]),
        "max_mag_place": str(biggest["place"]),
        "max_mag_date": str(biggest["time"].date()),
        "avg_depth": float(df["depth"].mean()),
        "median_depth": float(df["depth"].median()),
        "most_active_year": int(year_counts.idxmax()),
        "most_active_year_count": int(year_counts.max()),
        "most_active_region": str(region_counts.idxmax()),
        "most_active_region_count": int(region_counts.max()),
        "most_active_zone": str(zone_counts.idxmax()),
        "most_active_zone_count": int(zone_counts.max()),
        "n_regions": int(df["region"].nunique()),
        "start": str(df["time"].min().date()),
        "end": str(df["time"].max().date()),
    }


# =========================================================================== #
# Phase 4 - Temporal / trend analysis
# =========================================================================== #
def yearly_stats(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("year")
    out = pd.DataFrame({
        "events": g.size(),
        "mean_mag": g["mag"].mean(),
        "max_mag": g["mag"].max(),
        "median_depth": g["depth"].median(),
        "mean_depth": g["depth"].mean(),
        "m6_plus": g["mag"].apply(lambda s: int((s >= 6).sum())),
        "energy_joules": g["energy_joules"].sum(),
    })
    out["yoy_change_pct"] = out["events"].pct_change() * 100
    mean, std = out["events"].mean(), out["events"].std(ddof=1)
    out["z_score"] = (out["events"] - mean) / std if std and std > 0 else 0.0
    return out.reset_index()


def yearly_by_category(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Counts per year split by magnitude or depth category (for stacked area charts)."""
    t = df.groupby(["year", column], observed=False).size().reset_index(name="events")
    return t


def monthly_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Events per calendar month (all years combined) plus a per-day rate,
    because months have different lengths."""
    counts = df.groupby("month").size().reindex(range(1, 13), fill_value=0)
    days_in_month = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    n_years = max(df["year"].nunique(), 1)
    out = pd.DataFrame({"month": range(1, 13), "month_name": MONTH_NAMES,
                        "events": counts.values,
                        "events_per_day": counts.values / (days_in_month * n_years)})
    return out


def monthly_series(df: pd.DataFrame) -> pd.DataFrame:
    """Continuous month-by-month time series with a 12-month rolling mean."""
    s = df.set_index("time").resample("MS")["mag"].agg(["size", "max"])
    s.columns = ["events", "max_mag"]
    s["rolling_12m"] = s["events"].rolling(12, min_periods=6).mean()
    s.index = s.index.tz_localize(None)
    return s.reset_index().rename(columns={"time": "month_start"})


def weekday_profile(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby("day_of_week", observed=False).size()
            .reindex(DAY_NAMES, fill_value=0).rename("events").reset_index())


def hourly_profile(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby("hour").size().reindex(range(24), fill_value=0)
            .rename("events").reset_index())


def quarter_profile(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby("quarter").size().reindex(["Q1", "Q2", "Q3", "Q4"], fill_value=0)
            .rename("events").reset_index())


def trend_test(yearly: pd.DataFrame, column: str = "events") -> dict:
    """Linear regression of a yearly series on year + Spearman rank test (monotonic trend)."""
    if len(yearly) < 3:
        return {}
    lr = stats.linregress(yearly["year"], yearly[column])
    rho, p_rho = stats.spearmanr(yearly["year"], yearly[column])
    return {"slope_per_year": float(lr.slope), "r": float(lr.rvalue),
            "r_squared": float(lr.rvalue ** 2), "p_value": float(lr.pvalue),
            "spearman_rho": float(rho), "spearman_p": float(p_rho)}


def high_activity_periods(df: pd.DataFrame, top_n: int = 5) -> dict:
    """Years whose count is > 1 standard deviation above the mean,
    and the busiest individual months (with the largest event in each)."""
    ys = yearly_stats(df)
    high_years = ys.loc[ys["z_score"] > 1, ["year", "events", "z_score", "max_mag"]]
    monthly = (df.groupby("year_month")
               .agg(events=("mag", "size"), max_mag=("mag", "max"))
               .sort_values("events", ascending=False).head(top_n))
    # Name the largest event of each busy month (explains the spike, e.g. a mainshock + aftershocks)
    biggest = (df.sort_values("mag", ascending=False)
               .drop_duplicates("year_month").set_index("year_month")["place"])
    monthly["largest_event_place"] = biggest.reindex(monthly.index).values
    return {"high_years": high_years.reset_index(drop=True),
            "busiest_months": monthly.reset_index()}


def hour_uniformity_test(df: pd.DataFrame) -> dict:
    """Chi-square goodness-of-fit: are events spread evenly over the 24 UTC hours?
    (Caveat: aftershocks are not independent events, so p-values are approximate.)"""
    obs = hourly_profile(df)["events"].values
    if obs.sum() == 0:
        return {}
    chi2, p = stats.chisquare(obs)
    return {"chi2": float(chi2), "p_value": float(p), "dof": 23,
            "max_dev_pct": float((obs.max() / obs.mean() - 1) * 100),
            "min_dev_pct": float((obs.min() / obs.mean() - 1) * 100)}


# =========================================================================== #
# Phase 5 - Distribution analysis
# =========================================================================== #
def category_table(df: pd.DataFrame, column: str, labels: list[str]) -> pd.DataFrame:
    counts = df[column].value_counts().reindex(labels, fill_value=0)
    out = pd.DataFrame({column: labels, "events": counts.values})
    total = out["events"].sum()
    out["percent"] = out["events"] / total * 100 if total else 0.0
    return out


def magnitude_bins(df: pd.DataFrame, width: float = 0.1) -> pd.DataFrame:
    """Histogram of magnitude in fixed-width bins (computed server-side)."""
    lo = 4.5
    hi = max(df["mag"].max(), lo + width) + width
    edges = np.round(np.arange(lo, hi + 1e-9, width), 2)
    counts, edges = np.histogram(df["mag"], bins=edges)
    return pd.DataFrame({"bin_start": edges[:-1], "bin_end": edges[1:], "events": counts})


def most_common_magnitude_range(df: pd.DataFrame) -> dict:
    """Most common 0.5-wide magnitude range and the most common single 0.1 value."""
    half = (np.floor(df["mag"] * 2) / 2)
    vc = half.value_counts()
    lo = float(vc.idxmax())
    single = df["mag"].round(1).value_counts()
    return {"range": f"{lo:.1f}-{lo + 0.4:.1f}", "range_events": int(vc.max()),
            "range_percent": float(vc.max() / len(df) * 100),
            "modal_value": float(single.idxmax()), "modal_events": int(single.max())}


def depth_bins(df: pd.DataFrame, width: float = 10) -> pd.DataFrame:
    hi = max(df["depth"].max(), width) + width
    counts, edges = np.histogram(df["depth"], bins=np.arange(0, hi + 1e-9, width))
    return pd.DataFrame({"bin_start": edges[:-1], "bin_end": edges[1:], "events": counts})


def box_stats(df: pd.DataFrame, value: str, group: str, order: list[str] | None = None) -> pd.DataFrame:
    """Five-number summary per group with Tukey fences (1.5 x IQR).
    Pre-computing keeps the dashboard fast with 180k rows."""
    rows = []
    groups = order if order is not None else sorted(df[group].dropna().unique())
    for g in groups:
        s = df.loc[df[group] == g, value].dropna()
        if s.empty:
            continue
        q1, med, q3 = s.quantile([0.25, 0.5, 0.75])
        iqr = q3 - q1
        lower = s[s >= q1 - 1.5 * iqr].min()
        upper = s[s <= q3 + 1.5 * iqr].max()
        n_out = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())
        rows.append({group: g, "n": len(s), "min": s.min(), "q1": q1, "median": med,
                     "q3": q3, "max": s.max(), "mean": s.mean(), "lowerfence": lower,
                     "upperfence": upper, "outliers": n_out})
    return pd.DataFrame(rows)


def region_counts(df: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
    g = df.groupby("region").agg(events=("mag", "size"), mean_mag=("mag", "mean"),
                                 max_mag=("mag", "max"), median_depth=("depth", "median"),
                                 zone=("zone", "first"))
    g["percent"] = g["events"] / len(df) * 100
    return g.sort_values("events", ascending=False).head(top_n).reset_index()


def zone_counts(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("zone").agg(events=("mag", "size"), mean_mag=("mag", "mean"),
                               max_mag=("mag", "max"), median_depth=("depth", "median"),
                               m6_plus=("mag", lambda s: int((s >= 6).sum())))
    g["percent"] = g["events"] / len(df) * 100
    return g.sort_values("events", ascending=False).reset_index()


def hotspots(df: pd.DataFrame, cell_deg: float = 2.0, top_n: int = 15) -> pd.DataFrame:
    """Grid-based hotspot detection: split the globe into cell_deg x cell_deg cells,
    count events per cell, and report the densest cells with their dominant region."""
    d = df.assign(cell_lat=np.floor(df["latitude"] / cell_deg) * cell_deg + cell_deg / 2,
                  cell_lon=np.floor(df["longitude"] / cell_deg) * cell_deg + cell_deg / 2)
    g = d.groupby(["cell_lat", "cell_lon"]).agg(
        events=("mag", "size"), mean_mag=("mag", "mean"), max_mag=("mag", "max"),
        median_depth=("depth", "median"))
    # Dominant (most frequent) region in each cell - vectorised for speed
    rc = d.groupby(["cell_lat", "cell_lon", "region"]).size().reset_index(name="n")
    rc = rc.sort_values("n", ascending=False).drop_duplicates(["cell_lat", "cell_lon"])
    g = g.join(rc.set_index(["cell_lat", "cell_lon"])["region"])
    g = g.sort_values("events", ascending=False).reset_index()
    g["share_pct"] = g["events"] / len(df) * 100
    g["rank"] = np.arange(1, len(g) + 1)
    return g.head(top_n)


def events_in_area(df: pd.DataFrame, lats, lons) -> pd.Series:
    """Boolean mask: which events lie inside the area outlined by the given points
    (their convex hull). Used to turn a map selection of the *drawn* events into a
    selection of *all* events in that area. Handles selections that cross the 180° meridian."""
    from matplotlib.path import Path as MplPath
    from scipy.spatial import ConvexHull, QhullError

    lats, lons = np.asarray(lats, float), np.asarray(lons, float)
    data_lon = df["longitude"].to_numpy()
    if lons.size and lons.max() - lons.min() > 180:  # selection wraps the date line
        lons = np.where(lons < 0, lons + 360, lons)
        data_lon = np.where(data_lon < 0, data_lon + 360, data_lon)
    pts = np.column_stack([lons, lats])
    try:
        hull = ConvexHull(pts)
    except (QhullError, ValueError):  # fewer than 3 points or all on a line
        return pd.Series(False, index=df.index)
    path = MplPath(pts[hull.vertices])
    inside = path.contains_points(np.column_stack([data_lon, df["latitude"].to_numpy()]), radius=1e-6)
    return pd.Series(inside, index=df.index)


def hotspot_concentration(df: pd.DataFrame, cell_deg: float = 2.0) -> dict:
    """What share of all events fall in the busiest 1% / 10% of occupied grid cells?"""
    d = df.assign(c=(np.floor(df["latitude"] / cell_deg).astype(int).astype(str) + "_" +
                     np.floor(df["longitude"] / cell_deg).astype(int).astype(str)))
    counts = d["c"].value_counts().values
    total_cells_globe = int((180 / cell_deg) * (360 / cell_deg))
    top10 = counts[: max(1, int(len(counts) * 0.10))].sum() / counts.sum() * 100
    return {"occupied_cells": int(len(counts)), "total_cells": total_cells_globe,
            "occupied_pct": len(counts) / total_cells_globe * 100,
            "top10pct_cells_share": float(top10)}


# =========================================================================== #
# Phase 6 - Correlation analysis
# =========================================================================== #
def correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> pd.DataFrame:
    cols = [c for c in CORR_COLUMNS if c in df.columns]
    return df[cols].corr(method=method)


def pair_correlation(x: pd.Series, y: pd.Series) -> dict:
    """Pearson (linear) and Spearman (rank / monotonic) correlation with p-values."""
    mask = x.notna() & y.notna()
    x, y = x[mask], y[mask]
    if len(x) < 3 or x.nunique() < 2 or y.nunique() < 2:
        return {}
    pr, pp = stats.pearsonr(x, y)
    sr, sp = stats.spearmanr(x, y)
    return {"n": int(len(x)), "pearson_r": float(pr), "pearson_p": float(pp),
            "spearman_rho": float(sr), "spearman_p": float(sp),
            "r_squared": float(pr ** 2),
            "strength": describe_strength(sr), "direction": describe_direction(sr)}


def gutenberg_richter(df: pd.DataFrame, mc: float = 4.5, dm: float = 0.1) -> dict:
    """Magnitude vs frequency (the Gutenberg-Richter relation  log10 N(>=M) = a - b*M).

    For each magnitude M we count N(>=M), the number of events at least that strong.
    A straight line in log10(N) vs M means frequency falls by a constant factor for
    every unit increase in magnitude. b-value ~1 means ~10x fewer events per +1 M.
    Two b-value estimates are given:
      * least-squares fit of the line (easy to visualise)
      * Aki (1965) maximum-likelihood estimate  b = log10(e) / (mean(M) - (Mc - dM/2))
    """
    mags = df["mag"].round(1)
    mags = mags[mags >= mc]
    if len(mags) < 50:
        return {}
    grid = np.round(np.arange(mc, mags.max() + dm / 2, dm), 1)
    cum = np.array([(mags >= m).sum() for m in grid])
    non_cum = np.array([(mags == m).sum() for m in grid])
    keep = cum > 0
    table = pd.DataFrame({"magnitude": grid[keep], "cumulative_n": cum[keep],
                          "n_in_bin": non_cum[keep]})
    table["log10_cumulative_n"] = np.log10(table["cumulative_n"])
    lr = stats.linregress(table["magnitude"], table["log10_cumulative_n"])
    b_mle = np.log10(np.e) / (mags.mean() - (mc - dm / 2))
    return {"table": table, "b_value_lsq": float(-lr.slope), "a_value": float(lr.intercept),
            "r": float(lr.rvalue), "r_squared": float(lr.rvalue ** 2),
            "p_value": float(lr.pvalue), "b_value_mle": float(b_mle)}


def depth_by_group_test(df: pd.DataFrame, group: str = "zone") -> dict:
    """Kruskal-Wallis H-test: do depth distributions differ between groups?
    (non-parametric, because depth is strongly skewed)."""
    samples = [s["depth"].values for _, s in df.groupby(group, observed=True) if len(s) >= 5]
    if len(samples) < 2:
        return {}
    h, p = stats.kruskal(*samples)
    n = sum(len(s) for s in samples)
    k = len(samples)
    eps2 = (h - k + 1) / (n - k) if n > k else np.nan  # epsilon-squared effect size
    return {"H": float(h), "p_value": float(p), "groups": k, "epsilon_squared": float(eps2)}


def magnitude_by_depth_category(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("depth_category", observed=False).agg(
        events=("mag", "size"), mean_mag=("mag", "mean"), median_mag=("mag", "median"),
        share_m6_plus=("mag", lambda s: (s >= 6).mean() * 100 if len(s) else np.nan))
    return g.reset_index()


def crosstab_mag_depth(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Magnitude category x depth category counts and a chi-square test of independence."""
    ct = pd.crosstab(df["mag_category"], df["depth_category"])
    ct = ct.loc[ct.sum(axis=1) > 0, ct.sum(axis=0) > 0]
    if ct.shape[0] < 2 or ct.shape[1] < 2:
        return ct, {}
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    n = ct.values.sum()
    cramers_v = np.sqrt(chi2 / (n * (min(ct.shape) - 1)))
    return ct, {"chi2": float(chi2), "p_value": float(p), "dof": int(dof),
                "cramers_v": float(cramers_v)}


# =========================================================================== #
# Phase 12 - Data-driven findings (no hard-coded answers)
# =========================================================================== #
def generate_insights(df: pd.DataFrame) -> list[dict]:
    """Return a list of {title, text} findings computed from `df`."""
    if len(df) < 30:
        return [{"title": "Not enough data",
                 "text": "Widen the filters to at least 30 events to generate findings."}]
    out: list[dict] = []
    k = compute_kpis(df)
    ys = yearly_stats(df)

    # 1. Busiest year
    out.append({"title": "Most active year",
                "text": f"{k['most_active_year']} recorded the most events "
                        f"({k['most_active_year_count']:,}), versus an average of "
                        f"{ys['events'].mean():,.0f} per year across {len(ys)} years."})

    # 2. Trend over time
    tt = trend_test(ys)
    if tt:
        sig = tt["spearman_p"] < 0.05
        direction = "upward" if tt["spearman_rho"] > 0 else "downward"
        trend_text = (f"a statistically significant {direction} trend "
                      f"(Spearman rho = {tt['spearman_rho']:.2f}, {p_text(tt['spearman_p'])})"
                      if sig else
                      f"no statistically significant monotonic trend "
                      f"(Spearman rho = {tt['spearman_rho']:.2f}, {p_text(tt['spearman_p'])})")
        text = (f"Yearly event counts show {trend_text}; the linear fit changes by "
                f"{tt['slope_per_year']:+.1f} events/year (R² = {tt['r_squared']:.2f}).")
        t6 = trend_test(ys, "m6_plus")
        tm = trend_test(ys, "mean_mag")
        if t6 and tm:
            text += (f" For M6+ events alone the trend is rho = {t6['spearman_rho']:.2f} "
                     f"({p_text(t6['spearman_p'])}), and mean magnitude changes by "
                     f"{tm['slope_per_year']:+.4f}/year (rho = {tm['spearman_rho']:.2f}). "
                     "A rising count of small events with a falling mean magnitude is consistent "
                     "with improved detection by growing seismic networks, so it should not be "
                     "read as the Earth becoming more active.")
        out.append({"title": "Change in activity over time", "text": text})

    # 3. High activity periods
    hap = high_activity_periods(df, top_n=1)
    if not hap["busiest_months"].empty:
        m = hap["busiest_months"].iloc[0]
        out.append({"title": "Peak month",
                    "text": f"The single busiest month was {m['year_month']} with {int(m['events']):,} "
                            f"events; its largest event was M{m['max_mag']:.1f} "
                            f"({m['largest_event_place']}). Large mainshocks are followed by "
                            "many aftershocks, which produces these spikes."})

    # 4. Regions
    rc = region_counts(df, top_n=3)
    top3_share = rc["percent"].sum()
    out.append({"title": "Most active regions",
                "text": f"{', '.join(rc['region'])} are the three most active regions, together "
                        f"accounting for {top3_share:.1f}% of all events. "
                        f"{k['most_active_zone']} is the most active geographical zone "
                        f"({k['most_active_zone_count'] / k['total_events'] * 100:.1f}% of events)."})

    # 5. Hotspot concentration
    hc = hotspot_concentration(df)
    out.append({"title": "Activity is highly concentrated",
                "text": f"Only {hc['occupied_pct']:.1f}% of the 2°x2° cells covering the globe recorded "
                        f"any event, and the busiest 10% of those cells contain "
                        f"{hc['top10pct_cells_share']:.1f}% of all events - seismicity is concentrated "
                        "along plate boundaries rather than spread evenly."})

    # 6. Magnitude
    mcr = most_common_magnitude_range(df)
    mag_tab = category_table(df, "mag_category", MAG_LABELS)
    strong = mag_tab.loc[mag_tab["mag_category"].isin(MAG_LABELS[2:]), "percent"].sum()
    out.append({"title": "Most common magnitude range",
                "text": f"M{mcr['range']} is the most common range ({mcr['range_percent']:.1f}% of events). "
                        f"Only {strong:.2f}% of events are M6.0 or stronger."})

    # 7. Gutenberg-Richter
    gr = gutenberg_richter(df)
    if gr:
        out.append({"title": "Magnitude vs frequency",
                    "text": f"Frequency drops roughly {10 ** gr['b_value_lsq']:.0f}x for every +1 magnitude "
                            f"(Gutenberg-Richter b-value ≈ {gr['b_value_lsq']:.2f} least-squares, "
                            f"{gr['b_value_mle']:.2f} max-likelihood; log-linear fit R² = {gr['r_squared']:.3f})."})

    # 8. Depth
    dt = category_table(df, "depth_category", DEPTH_LABELS)
    sh = dt.loc[dt["depth_category"] == DEPTH_LABELS[0], "percent"].iloc[0]
    deep = dt.loc[dt["depth_category"] == DEPTH_LABELS[2], "percent"].iloc[0]
    out.append({"title": "Depth profile",
                "text": f"{sh:.1f}% of events are shallow (< 70 km) and {deep:.1f}% are deep "
                        f"(> 300 km). Median depth is {k['median_depth']:.1f} km while the mean is "
                        f"{k['avg_depth']:.1f} km - a right-skewed distribution pulled up by deep events."})

    # 9. Magnitude vs depth
    pc = pair_correlation(df["mag"], df["depth"])
    if pc:
        out.append({"title": "Magnitude vs depth",
                    "text": f"The correlation between magnitude and depth is {pc['strength']} "
                            f"(Pearson r = {pc['pearson_r']:.3f}, Spearman rho = {pc['spearman_rho']:.3f}). "
                            f"Depth explains only {pc['r_squared'] * 100:.2f}% of the variation in "
                            "magnitude: with this many events even tiny correlations are 'significant' "
                            f"({p_text(pc['spearman_p'])}), so the effect size is what matters."})
    return out
