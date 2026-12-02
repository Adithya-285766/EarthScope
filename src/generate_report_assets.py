"""
Phase 10 - Generate report figures and the key-findings document
================================================================
Runs every analysis on the full cleaned dataset and writes:
    report/figures/*.png        static charts for the written report
    report/key_findings.md      all computed statistics + findings (no hand-typed numbers)

Run:  python src/generate_report_assets.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import analysis as A  # noqa: E402
import static_plots as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report" / "figures"


def md_table(df, floatfmt: dict | None = None) -> str:
    floatfmt = floatfmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if c in floatfmt:
                spec = floatfmt[c]
                if spec in ("d", ","):  # integer columns (iterrows may upcast them to float)
                    v = int(v)
                cells.append(format(v, spec))
            elif isinstance(v, float):
                cells.append(f"{v:,.2f}")
            elif isinstance(v, int):
                cells.append(f"{v:,}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    df = A.load_clean()
    print(f"Loaded {len(df):,} cleaned events")

    k = A.compute_kpis(df)
    ys = A.yearly_stats(df)
    tt, tm, t6 = A.trend_test(ys), A.trend_test(ys, "mean_mag"), A.trend_test(ys, "m6_plus")
    hap = A.high_activity_periods(df)
    mp = A.monthly_profile(df)
    hut = A.hour_uniformity_test(df)
    mag_tab = A.category_table(df, "mag_category", A.MAG_LABELS)
    dep_tab = A.category_table(df, "depth_category", A.DEPTH_LABELS)
    mcr = A.most_common_magnitude_range(df)
    rc = A.region_counts(df, 15)
    zc = A.zone_counts(df)
    hs = A.hotspots(df, 2.0, 10)
    hc = A.hotspot_concentration(df)
    cm_p, cm_s = A.correlation_matrix(df, "pearson"), A.correlation_matrix(df, "spearman")
    md = A.pair_correlation(df["mag"], df["depth"])
    ld = A.pair_correlation(df["abs_latitude"], df["depth"])
    yd = A.pair_correlation(df["year"], df["depth"])
    gr = A.gutenberg_richter(df)
    kw = A.depth_by_group_test(df, "zone")
    mbd = A.magnitude_by_depth_category(df)
    ct, chi = A.crosstab_mag_depth(df)

    # ---------------- figures ----------------
    figs = {
        "01_yearly_frequency.png": S.yearly_line(ys, tt),
        "02_monthly_area.png": S.monthly_area(A.monthly_series(df)),
        "03_yearly_depth_stacked_area.png": S.stacked_area(A.yearly_by_category(df, "depth_category"),
                                                           "depth_category", S.DEPTH,
                                                           "Yearly events by depth class (stacked area)"),
        "04_month_of_year.png": S.bar(mp, "month_name", "events_per_day",
                                      "Month-wise pattern (events per day, normalised for month length)",
                                      "Month", "Average earthquakes per day"),
        "05_yoy_change.png": S.yoy_bar(ys),
        "06_magnitude_trend.png": S.mag_trend(ys, tm),
        "07_magnitude_histogram.png": S.mag_histogram(df),
        "08_magnitude_classes.png": S.category_barh(mag_tab, "mag_category", S.MAG, "Events by magnitude class"),
        "09_depth_histogram.png": S.depth_histogram(df),
        "10_depth_classes.png": S.category_barh(dep_tab, "depth_category", S.DEPTH, "Events by depth class"),
        "11_box_mag_by_depth.png": S.boxplot(df, "depth_category", "mag", A.DEPTH_LABELS, S.DEPTH,
                                             "Magnitude by depth class (box plot)", "Magnitude"),
        "12_box_depth_by_mag.png": S.boxplot(df, "mag_category", "depth", A.MAG_LABELS, S.MAG,
                                             "Depth by magnitude class (box plot)", "Depth (km)", invert=True),
        "13_top_regions.png": S.horizontal_counts(rc, "region", "Top 15 countries / regions by frequency"),
        "14_zones.png": S.horizontal_counts(zc, "zone", "Events by geographical zone"),
        "15_world_map.png": S.world_scatter(df),
        "16_hotspot_density.png": S.hexbin_density(df),
        "17_corr_pearson.png": S.corr_heatmap(cm_p, "Pearson correlation matrix"),
        "18_corr_spearman.png": S.corr_heatmap(cm_s, "Spearman correlation matrix"),
        "19_mag_vs_depth_scatter.png": S.mag_depth_scatter(df),
        "20_gutenberg_richter.png": S.gutenberg_richter(gr),
        "21_depth_by_zone.png": S.depth_by_zone(df),
    }
    for name, fig in figs.items():
        S.save(fig, FIG / name)
    print(f"Saved {len(figs)} figures -> {FIG}")

    # ---------------- key findings markdown ----------------
    yt = ys[["year", "events", "mean_mag", "max_mag", "m6_plus", "yoy_change_pct", "z_score"]].copy()
    yt["yoy_change_pct"] = yt["yoy_change_pct"].fillna(0)
    bm = hap["busiest_months"]
    L = [
        "# EarthScope - Key Findings (computed)",
        "",
        "_Every number in this file was produced by `src/generate_report_assets.py` from "
        "`data/cleaned_earthquake_data.csv`. Re-run the script after re-downloading the data and the "
        "numbers update automatically._",
        "",
        "## 1. Overview",
        "",
        f"- Events analysed: **{k['total_events']:,}** (global, M4.5+, {k['start']} to {k['end']})",
        f"- Average magnitude: **{k['avg_magnitude']:.2f}**; maximum: **M{k['max_magnitude']:.1f}** "
        f"({k['max_mag_place']}, {k['max_mag_date']})",
        f"- Average depth: **{k['avg_depth']:.1f} km**; median depth: **{k['median_depth']:.1f} km**",
        f"- Most active year: **{k['most_active_year']}** ({k['most_active_year_count']:,} events)",
        f"- Most active region: **{k['most_active_region']}** ({k['most_active_region_count']:,} events); "
        f"most active zone: **{k['most_active_zone']}** ({k['most_active_zone_count']:,})",
        f"- Distinct regions: {k['n_regions']}",
        "",
        "## 2. Findings (auto-generated sentences)",
        "",
    ]
    for i, ins in enumerate(A.generate_insights(df), 1):
        L.append(f"{i}. **{ins['title']}** - {ins['text']}")
    L += [
        "",
        "## 3. Trend analysis",
        "",
        md_table(yt, {"mean_mag": ".3f", "max_mag": ".1f", "yoy_change_pct": "+.1f", "z_score": "+.2f",
                      "events": ",", "m6_plus": ",", "year": "d"}),
        "",
        f"- Trend in yearly counts: slope {tt['slope_per_year']:+.1f} events/year, R² = {tt['r_squared']:.3f}, "
        f"Pearson {A.p_text(tt['p_value'])}; Spearman rho = {tt['spearman_rho']:.3f} ({A.p_text(tt['spearman_p'])})",
        f"- Trend in M6+ counts: Spearman rho = {t6['spearman_rho']:.3f} ({A.p_text(t6['spearman_p'])})",
        f"- Trend in mean magnitude: {tm['slope_per_year']:+.4f}/year, Spearman rho = {tm['spearman_rho']:.3f} "
        f"({A.p_text(tm['spearman_p'])})",
        "- High-activity years (z > 1): " + ", ".join(
            f"{int(r.year)} ({int(r.events):,}, z = {r.z_score:+.2f})" for r in hap["high_years"].itertuples()),
        "",
        "Busiest months:",
        "",
        md_table(bm.rename(columns={"year_month": "month", "largest_event_place": "largest event"}),
                 {"max_mag": ".1f", "events": ","}),
        "",
        "Month-of-year profile (events per day normalises for month length):",
        "",
        md_table(mp[["month_name", "events", "events_per_day"]], {"events": ",", "events_per_day": ".2f"}),
        "",
        f"- Hour-of-day chi-square test: chi2 = {hut['chi2']:.1f}, dof = 23, {A.p_text(hut['p_value'])}; "
        f"busiest hour is {hut['max_dev_pct']:+.1f}% and quietest {hut['min_dev_pct']:+.1f}% vs the mean "
        "(note: aftershocks are not independent, so the p-value is approximate).",
        "",
        "## 4. Distribution analysis",
        "",
        "Magnitude classes:",
        "",
        md_table(mag_tab, {"events": ",", "percent": ".2f"}),
        "",
        f"- Most common 0.5-wide range: **M{mcr['range']}** ({mcr['range_percent']:.1f}%); modal value "
        f"M{mcr['modal_value']:.1f} ({mcr['modal_events']:,} events)",
        "",
        "Depth classes (Shallow 0-70 km, Intermediate 70-300 km, Deep 300-700 km):",
        "",
        md_table(dep_tab, {"events": ",", "percent": ".2f"}),
        "",
        "Top 15 regions:",
        "",
        md_table(rc[["region", "zone", "events", "percent", "mean_mag", "max_mag", "median_depth"]],
                 {"events": ",", "percent": ".2f", "mean_mag": ".2f", "max_mag": ".1f", "median_depth": ".1f"}),
        "",
        "Geographical zones:",
        "",
        md_table(zc, {"events": ",", "percent": ".2f", "mean_mag": ".2f", "max_mag": ".1f",
                      "median_depth": ".1f", "m6_plus": ","}),
        "",
        "Top 10 hotspot cells (2° x 2°):",
        "",
        md_table(hs[["rank", "region", "cell_lat", "cell_lon", "events", "share_pct", "mean_mag", "max_mag"]],
                 {"rank": "d", "cell_lat": "+.0f", "cell_lon": "+.0f", "events": ",", "share_pct": ".2f",
                  "mean_mag": ".2f", "max_mag": ".1f"}),
        "",
        f"- {hc['occupied_cells']:,} of {hc['total_cells']:,} cells ({hc['occupied_pct']:.1f}%) contain at least "
        f"one event; the busiest 10% of occupied cells hold {hc['top10pct_cells_share']:.1f}% of all events.",
        "",
        "## 5. Correlation analysis",
        "",
        "Pearson matrix:",
        "",
        md_table(cm_p.round(3).reset_index().rename(columns={"index": "variable"})),
        "",
        "Spearman matrix:",
        "",
        md_table(cm_s.round(3).reset_index().rename(columns={"index": "variable"})),
        "",
        "| Pair | Pearson r | p | Spearman rho | p | Strength |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for name, r in (("Magnitude vs depth", md), ("abs(latitude) vs depth", ld), ("Year vs depth", yd)):
        L.append(f"| {name} | {r['pearson_r']:.3f} | {A.format_p(r['pearson_p'])} | {r['spearman_rho']:.3f} | "
                 f"{A.format_p(r['spearman_p'])} | {r['strength']} |")
    L += [
        "",
        f"- Gutenberg-Richter: log10 N(>=M) = {gr['a_value']:.2f} - {gr['b_value_lsq']:.3f} M "
        f"(r = {gr['r']:.4f}, R² = {gr['r_squared']:.4f}); maximum-likelihood b = {gr['b_value_mle']:.3f}",
        f"- Kruskal-Wallis (depth across {kw['groups']} zones): H = {kw['H']:,.0f}, {A.p_text(kw['p_value'])}, "
        f"epsilon² = {kw['epsilon_squared']:.3f}",
        f"- Chi-square (magnitude class x depth class): chi2 = {chi['chi2']:,.1f}, dof = {chi['dof']}, "
        f"{A.p_text(chi['p_value'])}, Cramér's V = {chi['cramers_v']:.3f}",
        "",
        "Magnitude by depth class:",
        "",
        md_table(mbd, {"events": ",", "mean_mag": ".3f", "median_mag": ".1f", "share_m6_plus": ".2f"}),
        "",
    ]
    (ROOT / "report" / "key_findings.md").write_text("\n".join(L), encoding="utf-8")
    print("Saved report/key_findings.md")


if __name__ == "__main__":
    main()
