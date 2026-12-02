"""
Static Matplotlib / Seaborn figures (for the Jupyter notebook and the written report)
=====================================================================================
Same colour meaning as the dashboard (blue = counts, orange = magnitude,
violet = depth), in a light style that prints well on paper.
Each function takes the aggregated output of src/analysis.py and returns a Figure.
"""

from __future__ import annotations

import sys

import matplotlib

if "ipykernel" not in sys.modules:  # scripts: render without a display; notebooks keep inline plots
    matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from analysis import CORR_LABELS, DEPTH_LABELS, MAG_LABELS  # noqa: E402

COUNT = "#257de0"
MAG = dict(zip(MAG_LABELS, ["#f4b400", "#f57c00", "#e64a19", "#c62828", "#ad1457"]))
DEPTH = dict(zip(DEPTH_LABELS, ["#b3a6f2", "#7d66e8", "#4a2fb8"]))
INK, INK2, GRIDC = "#191919", "#666666", "#e7e7e7"
# Ramps that start at a clearly visible step (not white) so weak events stay visible
MAG_CMAP = LinearSegmentedColormap.from_list("mag", ["#f4b400", "#f57c00", "#e64a19", "#c62828", "#ad1457"])
DEPTH_CMAP = LinearSegmentedColormap.from_list("depth", ["#b3a6f2", "#7d66e8", "#4a2fb8", "#24135e"])

sns.set_theme(style="whitegrid", rc={
    "axes.edgecolor": "#c2c2c2", "grid.color": GRIDC, "axes.titleweight": "bold",
    "axes.titlesize": 12, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "font.family": "sans-serif", "figure.dpi": 110, "figure.max_open_warning": 0, "savefig.dpi": 150, "savefig.bbox": "tight"})


def _fig(w=9, h=4.2):
    return plt.subplots(figsize=(w, h))


def yearly_line(ys: pd.DataFrame, trend: dict | None = None):
    fig, ax = _fig()
    ax.plot(ys["year"], ys["events"], marker="o", color=COUNT, lw=2, label="Events per year")
    ax.axhline(ys["events"].mean(), ls=":", color=INK2, lw=1, label=f"Mean ({ys['events'].mean():,.0f})")
    if trend:
        x = ys["year"].to_numpy()
        ax.plot(x, trend["slope_per_year"] * (x - x.mean()) + ys["events"].mean(), "--",
                color="#84b9f3", lw=1.5, label="Linear trend")
    for _, r in ys[ys["z_score"] > 1].iterrows():
        ax.annotate(int(r["year"]), (r["year"], r["events"]), xytext=(0, 7),
                    textcoords="offset points", ha="center", fontsize=9, color=INK)
    ax.set(title="Year-wise earthquake frequency (M4.5+)", xlabel="Year", ylabel="Number of earthquakes")
    ax.legend(frameon=False)
    return fig


def monthly_area(ms: pd.DataFrame):
    fig, ax = _fig(11, 4)
    ax.fill_between(ms["month_start"], ms["events"], color=COUNT, alpha=0.3, lw=0)
    ax.plot(ms["month_start"], ms["events"], color=COUNT, lw=0.8, label="Events per month")
    ax.plot(ms["month_start"], ms["rolling_12m"], color=INK, lw=2, label="12-month rolling mean")
    ax.set(title="Monthly earthquake activity over time (area chart)", xlabel="Month",
           ylabel="Number of earthquakes")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, loc="upper left")
    return fig


def stacked_area(t: pd.DataFrame, column: str, colors: dict, title: str):
    fig, ax = _fig()
    pv = t.pivot(index="year", columns=column, values="events").fillna(0)
    cats = [c for c in colors if c in pv.columns]
    ax.stackplot(pv.index, [pv[c] for c in cats], labels=cats, colors=[colors[c] for c in cats],
                 edgecolor="white", lw=0.5)
    ax.set(title=title, xlabel="Year", ylabel="Number of earthquakes")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    return fig


def bar(df: pd.DataFrame, x: str, y: str, title: str, xlabel: str, ylabel: str, color=COUNT, mean_line=True):
    fig, ax = _fig(8, 3.8)
    ax.bar(df[x].astype(str), df[y], color=color, width=0.7)
    if mean_line:
        ax.axhline(df[y].mean(), ls=":", color=INK2, lw=1)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    return fig


def yoy_bar(ys: pd.DataFrame):
    d = ys.dropna(subset=["yoy_change_pct"])
    fig, ax = _fig()
    ax.bar(d["year"], d["yoy_change_pct"], color=np.where(d["yoy_change_pct"] >= 0, "#ec4647", COUNT))
    ax.axhline(0, color="#c2c2c2", lw=1)
    ax.set(title="Year-over-year change in frequency (red = increase, blue = decrease)",
           xlabel="Year", ylabel="Change vs previous year (%)")
    return fig


def mag_trend(ys: pd.DataFrame, trend: dict | None = None):
    fig, ax = _fig()
    ax.plot(ys["year"], ys["mean_mag"], marker="o", color=MAG[MAG_LABELS[1]], lw=2, label="Mean magnitude")
    if trend:
        x = ys["year"].to_numpy()
        ax.plot(x, trend["slope_per_year"] * (x - x.mean()) + ys["mean_mag"].mean(), "--",
                color=MAG[MAG_LABELS[3]], lw=1.5, label="Linear trend")
    ax.set(title="Average magnitude per year", xlabel="Year", ylabel="Mean magnitude")
    ax.legend(frameon=False)
    return fig


def mag_histogram(df: pd.DataFrame):
    fig, ax = _fig()
    bins = np.round(np.arange(4.5, df["mag"].max() + 0.2, 0.1), 2)
    n, edges, patches = ax.hist(df["mag"], bins=bins, color=MAG[MAG_LABELS[1]], edgecolor="white", lw=0.5)
    for p, left in zip(patches, edges[:-1]):
        lab = pd.cut([left + 1e-6], [4.5, 5, 6, 7, 8, 10], labels=MAG_LABELS, right=False)[0]
        p.set_facecolor(MAG[lab])
    ax.set_yscale("log")
    ax.set(title="Magnitude distribution (histogram, 0.1 bins, log scale)", xlabel="Magnitude",
           ylabel="Number of earthquakes (log)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in MAG.values()]
    ax.legend(handles, MAG.keys(), frameon=False, fontsize=8)
    return fig


def depth_histogram(df: pd.DataFrame):
    fig, ax = _fig()
    n, edges, patches = ax.hist(df["depth"], bins=np.arange(0, 720, 10), edgecolor="white", lw=0.4)
    for p, left in zip(patches, edges[:-1]):
        p.set_facecolor(DEPTH[DEPTH_LABELS[0]] if left < 70 else DEPTH[DEPTH_LABELS[1]] if left < 300
                        else DEPTH[DEPTH_LABELS[2]])
    for x in (70, 300):
        ax.axvline(x, ls=":", color=INK2)
        ax.text(x + 5, n.max() * 0.4, f"{x} km", color=INK2, fontsize=9)
    ax.set_yscale("log")
    ax.set(title="Depth distribution (histogram, 10 km bins, log scale)", xlabel="Depth (km)",
           ylabel="Number of earthquakes (log)")
    return fig


def category_barh(table: pd.DataFrame, column: str, colors: dict, title: str):
    fig, ax = _fig(8, 3.2)
    ax.barh(table[column], table["events"], color=[colors[c] for c in table[column]])
    for i, (e, p) in enumerate(zip(table["events"], table["percent"])):
        ax.text(e, i, f"  {e:,} ({p:.1f}%)" if p >= 1 else f"  {e:,} ({p:.2f}%)", va="center",
                fontsize=9, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, table["events"].max() * 1.35)
    ax.set(title=title, xlabel="Number of earthquakes", ylabel="")
    return fig


def boxplot(df: pd.DataFrame, x: str, y: str, order: list, colors: dict, title: str, ylabel: str,
            invert: bool = False):
    fig, ax = _fig()
    sns.boxplot(data=df, x=x, y=y, order=order, hue=x, hue_order=order, palette=colors, legend=False,
                ax=ax, fliersize=1.2, linewidth=1, flierprops=dict(alpha=0.25))
    ax.set(title=title, xlabel="", ylabel=ylabel)
    ax.tick_params(axis="x", labelsize=9)
    if invert:
        ax.invert_yaxis()
    return fig


def horizontal_counts(df: pd.DataFrame, label: str, title: str):
    d = df.sort_values("events")
    fig, ax = _fig(8, 0.32 * len(d) + 1.2)
    ax.barh(d[label], d["events"], color=COUNT)
    for i, (e, p) in enumerate(zip(d["events"], d["percent"])):
        ax.text(e, i, f"  {p:.1f}%", va="center", fontsize=8, color=INK2)
    ax.set_xlim(0, d["events"].max() * 1.15)
    ax.set(title=title, xlabel="Number of earthquakes", ylabel="")
    return fig


def world_scatter(df: pd.DataFrame, color_by: str = "mag", max_points: int = 6000):
    """Simple lat/lon scatter 'map' (no basemap dependency) - plate boundaries show up by themselves."""
    d = df.nlargest(max_points, "mag").sort_values("mag")
    fig, ax = _fig(11, 5.5)
    ax.set_facecolor("#f4f7fb")
    sc = ax.scatter(d["longitude"], d["latitude"], s=(d["mag"] - 4.3) ** 2.6 * 2,
                    c=d[color_by], cmap=MAG_CMAP if color_by == "mag" else DEPTH_CMAP,
                    alpha=0.7, edgecolors="white", linewidths=0.2)
    cb = fig.colorbar(sc, ax=ax, shrink=0.8, pad=0.01)
    cb.set_label("Magnitude" if color_by == "mag" else "Depth (km)")
    ax.set(xlim=(-180, 180), ylim=(-90, 90), xlabel="Longitude", ylabel="Latitude",
           title=f"Global distribution of the {len(d):,} strongest earthquakes (size & colour = "
                 f"{'magnitude' if color_by == 'mag' else 'depth'})")
    ax.set_aspect("equal")
    return fig


def hexbin_density(df: pd.DataFrame):
    fig, ax = _fig(11, 5.5)
    hb = ax.hexbin(df["longitude"], df["latitude"], gridsize=(90, 30), bins="log", cmap="Blues",
                   mincnt=1, extent=(-180, 180, -90, 90))
    fig.colorbar(hb, ax=ax, shrink=0.8, pad=0.01).set_label("Events per cell (log)")
    ax.set(xlim=(-180, 180), ylim=(-90, 90), xlabel="Longitude", ylabel="Latitude",
           title="Earthquake density (hexagonal bins, log colour scale) - hotspots")
    ax.set_aspect("equal")
    return fig


def corr_heatmap(cm: pd.DataFrame, title: str):
    fig, ax = _fig(7, 5.6)
    labels = [CORR_LABELS.get(c, c) for c in cm.columns]
    sns.heatmap(cm, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, center=0, square=True,
                xticklabels=labels, yticklabels=labels, linewidths=1, linecolor="white",
                cbar_kws={"label": "correlation coefficient", "shrink": 0.8}, ax=ax)
    ax.set_title(title)
    return fig


def mag_depth_scatter(df: pd.DataFrame, n: int = 8000, seed: int = 42):
    d = df.sample(min(n, len(df)), random_state=seed)
    rng = np.random.default_rng(seed)
    fig, ax = _fig()
    for cat, c in DEPTH.items():
        s = d[d["depth_category"] == cat]
        ax.scatter(s["mag"] + rng.uniform(-0.04, 0.04, len(s)), s["depth"], s=6, alpha=0.45, color=c,
                   label=cat)
    ax.invert_yaxis()
    ax.set(title=f"Magnitude vs depth (random sample of {len(d):,} events)", xlabel="Magnitude",
           ylabel="Depth (km)")
    ax.legend(frameon=False, markerscale=3, fontsize=9)
    return fig


def gutenberg_richter(gr: dict):
    t = gr["table"]
    fig, ax = _fig(8, 4.2)
    ax.scatter(t["magnitude"], t["cumulative_n"], color=MAG[MAG_LABELS[1]], s=22, label="Observed N(≥M)",
               zorder=3)
    ax.plot(t["magnitude"], 10 ** (gr["a_value"] - gr["b_value_lsq"] * t["magnitude"]), "--",
            color=MAG[MAG_LABELS[4]], label=f"Fit: log10 N = {gr['a_value']:.2f} - {gr['b_value_lsq']:.2f} M")
    ax.set_yscale("log")
    ax.set(title=f"Magnitude vs frequency (Gutenberg-Richter), R² = {gr['r_squared']:.3f}",
           xlabel="Magnitude M", ylabel="Events with magnitude ≥ M (log)")
    ax.legend(frameon=False)
    return fig


def depth_by_zone(df: pd.DataFrame):
    order = df.groupby("zone")["depth"].median().sort_values().index.tolist()
    fig, ax = _fig(10, 4.6)
    sns.boxplot(data=df, y="zone", x="depth", order=order, color=DEPTH[DEPTH_LABELS[0]], ax=ax,
                fliersize=0.8, linewidth=1, flierprops=dict(alpha=0.2))
    ax.set(title="Depth distribution by geographical zone", xlabel="Depth (km)", ylabel="")
    return fig


def save(fig, path) -> None:
    fig.savefig(path)
    plt.close(fig)
