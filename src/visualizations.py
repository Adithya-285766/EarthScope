"""
Interactive Plotly chart builders (used by the Streamlit dashboard)
===================================================================
Every function takes ALREADY-AGGREGATED data from src/analysis.py and returns a
plotly Figure. A single theme is applied everywhere so that the same idea always
looks the same (Gestalt principle of SIMILARITY):

    blue   -> event counts / frequency
    heat   -> magnitude   (yellow -> orange -> red -> magenta: hotter = stronger)
    violet -> depth       (ordered ramp: light = shallow, dark = deep)
    blue <-> grey <-> red -> correlation (negative / none / positive)
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from analysis import CORR_LABELS, DEPTH_LABELS, MAG_LABELS, MONTH_NAMES

# --------------------------------------------------------------------------- #
# Theme (dark scientific). Contrast of every mark colour vs the panel >= 3:1.
# --------------------------------------------------------------------------- #
PAGE_BG = "#0a1222"
PANEL_BG = "#111c33"
INK = "#e8eef8"
INK_2 = "#9aa7bd"
GRID = "#24314d"
AXIS = "#3a4866"
FONT = "Inter, 'Segoe UI', system-ui, sans-serif"

COUNT_COLOR = "#338ced"
COUNT_COLOR_2 = "#9dc8f7"          # lighter step of the same blue (secondary count series)
# Magnitude = "heat" ramp: yellow (light) -> orange -> red -> magenta (great). Hotter = stronger.
MAG_COLORS = dict(zip(MAG_LABELS, ["#ffd166", "#fb8b24", "#f25c3b", "#e0263a", "#d9219f"]))
MAG_ACCENT = "#fb8b24"
DEPTH_COLORS = dict(zip(DEPTH_LABELS, ["#c9c0f7", "#9887ef", "#6a4ce2"]))
MAG_SCALE = [[0, "#ffd166"], [0.25, "#fb8b24"], [0.5, "#f25c3b"], [0.75, "#e0263a"], [1, "#d9219f"]]
DEPTH_SCALE = [[0, "#d9d3fa"], [0.35, "#b0a3f3"], [0.7, "#8a75ea"], [1, "#6a4ce2"]]
COUNT_SCALE = [[0, "#1b4f8f"], [0.5, "#338ced"], [1, "#cce3fd"]]
DIVERGING = [[0, "#338ced"], [0.5, "#3a4257"], [1, "#eb6263"]]
POS_COLOR, NEG_COLOR = "#eb6263", "#338ced"


def _layout(fig: go.Figure, title: str, x_title: str | None = None,
            y_title: str | None = None, height: int = 380, legend: bool = True) -> go.Figure:
    # Title sits at the very top; the legend gets its own row between title and plot,
    # so the two never collide.
    fig.update_layout(
        title=dict(text=title, x=0.01, xanchor="left", y=0.985, yanchor="top", yref="container",
                   font=dict(size=16, color=INK)),
        height=height,
        paper_bgcolor=PANEL_BG, plot_bgcolor=PANEL_BG,
        font=dict(family=FONT, color=INK_2, size=12),
        margin=dict(l=60, r=24, t=84 if legend else 56, b=52),
        hoverlabel=dict(bgcolor="#0d1730", bordercolor=AXIS, font=dict(color=INK, family=FONT)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(color=INK_2)),
    )
    fig.update_xaxes(title_text=x_title, gridcolor=GRID, linecolor=AXIS, zeroline=False,
                     title_font=dict(color=INK_2), tickfont=dict(color=INK_2), automargin=True)
    fig.update_yaxes(title_text=y_title, gridcolor=GRID, linecolor=AXIS, zeroline=False,
                     title_font=dict(color=INK_2), tickfont=dict(color=INK_2), automargin=True)
    return fig


def empty_figure(message: str = "No data for the current filters", height: int = 300) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(color=INK_2, size=14),
                       xref="paper", yref="paper", x=0.5, y=0.5)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _layout(fig, "", height=height, legend=False)


# =========================================================================== #
# Temporal / trend charts
# =========================================================================== #
def yearly_trend_line(ys: pd.DataFrame, trend: dict | None = None) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ys["year"], y=ys["events"], mode="lines+markers", name="Events per year",
        line=dict(color=COUNT_COLOR, width=2.5), marker=dict(size=8, color=COUNT_COLOR),
        customdata=np.stack([ys["mean_mag"], ys["max_mag"], ys["yoy_change_pct"].fillna(0)], axis=-1),
        hovertemplate="<b>%{x}</b><br>Events: %{y:,}<br>Mean M: %{customdata[0]:.2f}"
                      "<br>Max M: %{customdata[1]:.1f}<br>Change vs prev. year: %{customdata[2]:+.1f}%"
                      "<extra></extra>"))
    mean = ys["events"].mean()
    fig.add_hline(y=mean, line=dict(color=INK_2, dash="dot", width=1),
                  annotation_text=f"Average {mean:,.0f}", annotation_font_color=INK_2,
                  annotation_position="top left")
    if trend and len(ys) >= 3:
        x = ys["year"].to_numpy()
        y_fit = trend["slope_per_year"] * (x - x.mean()) + ys["events"].mean()
        fig.add_trace(go.Scatter(x=x, y=y_fit, mode="lines", name="Linear trend",
                                 line=dict(color=COUNT_COLOR_2, width=1.5, dash="dash"),
                                 hoverinfo="skip"))
    # Direct-label the high-activity years (z > 1)
    for _, r in ys[ys["z_score"] > 1].iterrows():
        fig.add_annotation(x=r["year"], y=r["events"], text=f"{int(r['year'])}",
                           showarrow=False, yshift=14, font=dict(color=INK, size=11))
    return _layout(fig, "Year-wise earthquake frequency", "Year", "Number of earthquakes")


def monthly_area(ms: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ms["month_start"], y=ms["events"], mode="lines", name="Events per month",
        line=dict(color=COUNT_COLOR, width=1), fill="tozeroy",
        fillcolor="rgba(51,140,237,0.25)",
        customdata=ms["max_mag"],
        hovertemplate="<b>%{x|%b %Y}</b><br>Events: %{y:,}<br>Largest: M%{customdata:.1f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=ms["month_start"], y=ms["rolling_12m"], mode="lines", name="12-month rolling mean",
        line=dict(color=INK, width=2),
        hovertemplate="%{x|%b %Y}<br>12-mo mean: %{y:,.0f}<extra></extra>"))
    fig.update_xaxes(rangeslider=dict(visible=True, bgcolor=PAGE_BG, thickness=0.06))
    return _layout(fig, "Monthly earthquake activity over time", "Month", "Number of earthquakes",
                   height=420)


def stacked_area_by_category(t: pd.DataFrame, column: str, colors: dict,
                             title: str, percent: bool = False) -> go.Figure:
    fig = go.Figure()
    pivot = t.pivot(index="year", columns=column, values="events").fillna(0)
    if percent:
        pivot = pivot.div(pivot.sum(axis=1).replace(0, np.nan), axis=0) * 100
    for cat in colors:
        if cat not in pivot.columns:
            continue
        fig.add_trace(go.Scatter(
            x=pivot.index, y=pivot[cat], name=cat, mode="lines", stackgroup="one",
            line=dict(width=0.5, color=colors[cat]), fillcolor=colors[cat],
            hovertemplate=f"<b>{cat}</b><br>%{{x}}: %{{y:,.1f}}{'%' if percent else ''}<extra></extra>"))
    return _layout(fig, title, "Year", "Share of events (%)" if percent else "Number of earthquakes")


def month_of_year_bar(mp: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=mp["month_name"], y=mp["events_per_day"], name="Events per day",
        marker=dict(color=COUNT_COLOR, cornerradius=4),
        customdata=mp["events"],
        hovertemplate="<b>%{x}</b><br>Avg events/day: %{y:.2f}<br>Total: %{customdata:,}<extra></extra>"))
    avg = mp["events_per_day"].mean()
    fig.add_hline(y=avg, line=dict(color=INK_2, dash="dot", width=1),
                  annotation_text=f"Mean {avg:.2f}/day", annotation_font_color=INK_2)
    fig.update_yaxes(rangemode="tozero")
    return _layout(fig, "Month-wise pattern (normalised for month length)", "Month",
                   "Average earthquakes per day", legend=False)


def simple_bar(df: pd.DataFrame, x: str, y: str, title: str, x_title: str, y_title: str,
               color: str = COUNT_COLOR, height: int = 340) -> go.Figure:
    fig = go.Figure(go.Bar(x=df[x], y=df[y], marker=dict(color=color, cornerradius=4),
                           hovertemplate="<b>%{x}</b><br>" + y_title + ": %{y:,}<extra></extra>"))
    avg = df[y].mean()
    fig.add_hline(y=avg, line=dict(color=INK_2, dash="dot", width=1),
                  annotation_text=f"Mean {avg:,.0f}", annotation_font_color=INK_2)
    return _layout(fig, title, x_title, y_title, height=height, legend=False)


def yoy_change_bar(ys: pd.DataFrame) -> go.Figure:
    d = ys.dropna(subset=["yoy_change_pct"])
    colors = np.where(d["yoy_change_pct"] >= 0, POS_COLOR, NEG_COLOR)
    fig = go.Figure(go.Bar(
        x=d["year"], y=d["yoy_change_pct"], marker=dict(color=colors, cornerradius=4),
        hovertemplate="<b>%{x}</b><br>Change: %{y:+.1f}%<extra></extra>", name="YoY change"))
    fig.add_hline(y=0, line=dict(color=AXIS, width=1))
    fig.add_annotation(text="▲ red = more events than previous year · ▼ blue = fewer",
                       xref="paper", yref="paper", x=0, y=1.08, showarrow=False,
                       font=dict(color=INK_2, size=11), xanchor="left")
    return _layout(fig, "Year-over-year change in frequency", "Year", "Change vs previous year (%)",
                   legend=False)


def magnitude_trend(ys: pd.DataFrame, trend: dict | None = None) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ys["year"], y=ys["mean_mag"], mode="lines+markers", name="Mean magnitude",
        line=dict(color=MAG_ACCENT, width=2.5), marker=dict(size=8),
        customdata=ys["max_mag"],
        hovertemplate="<b>%{x}</b><br>Mean M: %{y:.3f}<br>Max M: %{customdata:.1f}<extra></extra>"))
    if trend and len(ys) >= 3:
        x = ys["year"].to_numpy()
        y_fit = trend["slope_per_year"] * (x - x.mean()) + ys["mean_mag"].mean()
        fig.add_trace(go.Scatter(x=x, y=y_fit, mode="lines", name="Linear trend",
                                 line=dict(color=INK_2, width=1.5, dash="dash"), hoverinfo="skip"))
    return _layout(fig, "Average magnitude per year", "Year", "Mean magnitude")


def max_magnitude_bar(ys: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=ys["year"], y=ys["max_mag"], marker=dict(color=ys["max_mag"], colorscale=MAG_SCALE,
                                                   cmin=6, cmax=9.5, cornerradius=4),
        customdata=ys["m6_plus"],
        hovertemplate="<b>%{x}</b><br>Largest: M%{y:.1f}<br>M6+ events: %{customdata}<extra></extra>"))
    fig.update_yaxes(range=[6, max(9.5, ys["max_mag"].max() + 0.2)])
    return _layout(fig, "Largest earthquake of each year", "Year", "Maximum magnitude", legend=False)


# =========================================================================== #
# Distribution charts
# =========================================================================== #
def magnitude_histogram(bins: pd.DataFrame, log: bool = True, title: str | None = None,
                        height: int = 380) -> go.Figure:
    mids = (bins["bin_start"] + bins["bin_end"]) / 2
    cats = pd.cut(bins["bin_start"], [4.5, 5.0, 6.0, 7.0, 8.0, 10.0], labels=MAG_LABELS,
                  right=False, include_lowest=True)
    colors = [MAG_COLORS.get(c, MAG_COLORS[MAG_LABELS[0]]) for c in cats.astype(str)]
    fig = go.Figure(go.Bar(
        x=mids, y=bins["events"], width=(bins["bin_end"] - bins["bin_start"]) * 0.9,
        marker=dict(color=colors), name="Events",
        customdata=np.stack([bins["bin_start"], bins["bin_end"], cats.astype(str)], axis=-1),
        hovertemplate="M%{customdata[0]:.1f} - %{customdata[1]:.1f}<br>%{customdata[2]}"
                      "<br>Events: %{y:,}<extra></extra>"))
    if log:
        fig.update_yaxes(type="log")
        fig.add_annotation(text="log scale - each gridline is 10x more events", xref="paper", yref="paper",
                           x=1, y=1.08, showarrow=False, font=dict(color=INK_2, size=11), xanchor="right")
    return _layout(fig, title or "Magnitude distribution (histogram, 0.1 bins)", "Magnitude",
                   "Number of earthquakes" + (" (log scale)" if log else ""), legend=False, height=height)


def depth_histogram(bins: pd.DataFrame, log: bool = True, title: str | None = None,
                    height: int = 380) -> go.Figure:
    mids = (bins["bin_start"] + bins["bin_end"]) / 2
    cats = pd.cut(bins["bin_start"], [-0.001, 70, 300, 800], labels=DEPTH_LABELS, right=False)
    colors = [DEPTH_COLORS.get(c, DEPTH_COLORS[DEPTH_LABELS[0]]) for c in cats.astype(str)]
    fig = go.Figure(go.Bar(
        x=mids, y=bins["events"], width=(bins["bin_end"] - bins["bin_start"]) * 0.9,
        marker=dict(color=colors),
        customdata=np.stack([bins["bin_start"], bins["bin_end"], cats.astype(str)], axis=-1),
        hovertemplate="%{customdata[0]:.0f}-%{customdata[1]:.0f} km<br>%{customdata[2]}"
                      "<br>Events: %{y:,}<extra></extra>"))
    for x, lbl in ((70, "70 km"), (300, "300 km")):
        fig.add_vline(x=x, line=dict(color=INK_2, dash="dot", width=1),
                      annotation_text=lbl, annotation_font_color=INK_2)
    if log:
        fig.update_yaxes(type="log")
    return _layout(fig, title or "Depth distribution (histogram, 10 km bins)", "Depth (km)",
                   "Number of earthquakes" + (" (log scale)" if log else ""), legend=False, height=height)


def category_bar(table: pd.DataFrame, column: str, colors: dict, title: str) -> go.Figure:
    fig = go.Figure(go.Bar(
        y=table[column], x=table["events"], orientation="h",
        marker=dict(color=[colors[c] for c in table[column]], cornerradius=4),
        text=[f"{e:,}  ({p:.1f}%)" if p >= 1 or p == 0 else f"{e:,}  ({p:.2f}%)" for e, p in zip(table["events"], table["percent"])],
        textposition="outside", textfont=dict(color=INK),
        hovertemplate="<b>%{y}</b><br>Events: %{x:,}<extra></extra>", cliponaxis=False))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, table["events"].max() * 1.35 if table["events"].max() else 1])
    return _layout(fig, title, "Number of earthquakes", None, height=320, legend=False)


def box_from_stats(bs: pd.DataFrame, group: str, colors: dict, title: str,
                   y_title: str, x_title: str | None = None) -> go.Figure:
    """Box plot from pre-computed quartiles (fast for 180k rows)."""
    fig = go.Figure()
    for _, r in bs.iterrows():
        c = colors.get(r[group], COUNT_COLOR)
        fig.add_trace(go.Box(
            name=str(r[group]), x=[str(r[group])], q1=[r["q1"]], median=[r["median"]], q3=[r["q3"]],
            lowerfence=[r["lowerfence"]], upperfence=[r["upperfence"]], mean=[r["mean"]],
            marker=dict(color=c), line=dict(color=c, width=1.5), fillcolor=_alpha(c, 0.35),
            boxpoints=False, hoverinfo="name+y"))
        fig.add_trace(go.Scatter(  # show the max as a single outlier marker
            x=[str(r[group])], y=[r["max"]], mode="markers", showlegend=False,
            marker=dict(color=c, size=8, symbol="diamond-open"),
            hovertemplate=f"<b>{r[group]}</b><br>Max: %{{y:.1f}}<br>n = {int(r['n']):,}"
                          f"<br>Outliers beyond 1.5×IQR: {int(r['outliers']):,}<extra></extra>"))
    return _layout(fig, title, x_title, y_title, height=380, legend=False)


def _alpha(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


def horizontal_count_bar(df: pd.DataFrame, label: str, title: str, height: int = 460,
                         extra_hover: str = "") -> go.Figure:
    d = df.sort_values("events")
    fig = go.Figure(go.Bar(
        y=d[label], x=d["events"], orientation="h",
        marker=dict(color=COUNT_COLOR, cornerradius=4),
        text=[f"{p:.1f}%" for p in d["percent"]], textposition="outside",
        textfont=dict(color=INK_2), cliponaxis=False,
        customdata=np.stack([d["mean_mag"], d["max_mag"], d["median_depth"]], axis=-1),
        hovertemplate="<b>%{y}</b><br>Events: %{x:,}<br>Mean M: %{customdata[0]:.2f}"
                      "<br>Max M: %{customdata[1]:.1f}<br>Median depth: %{customdata[2]:.0f} km"
                      + extra_hover + "<extra></extra>"))
    fig.update_xaxes(range=[0, d["events"].max() * 1.15 if len(d) else 1])
    return _layout(fig, title, "Number of earthquakes", None, height=height, legend=False)


# =========================================================================== #
# Geographical charts
# =========================================================================== #
_GEO = dict(projection_type="natural earth", showland=True, landcolor="#1a2742",
            showocean=True, oceancolor="#0b1529", showcountries=True, countrycolor="#2d3c5c",
            coastlinecolor="#3a4a6e", showlakes=False, bgcolor=PANEL_BG,
            showframe=False, lataxis=dict(showgrid=True, gridcolor="#18233d"),
            lonaxis=dict(showgrid=True, gridcolor="#18233d"))


def event_map(df: pd.DataFrame, color_by: str = "mag", max_points: int = 4000,
              projection: str = "natural earth") -> go.Figure:
    """Global map of events. To avoid overcrowding, only the `max_points`
    strongest events are drawn (statistics elsewhere still use every event)."""
    d = df.nlargest(max_points, "mag").sort_values("mag")  # big ones drawn on top
    size = 3 + (d["mag"] - 4.5) ** 1.6 * 3.2
    if color_by == "depth":
        color, scale, cbar, cmin, cmax = d["depth"], DEPTH_SCALE, "Depth (km)", 0, 700
    else:
        color, scale, cbar, cmin, cmax = d["mag"], MAG_SCALE, "Magnitude", 4.5, max(8.0, d["mag"].max())
    fig = go.Figure(go.Scattergeo(
        lat=d["latitude"], lon=d["longitude"], mode="markers",
        marker=dict(size=size, color=color, colorscale=scale, cmin=cmin, cmax=cmax,
                    opacity=0.8, line=dict(width=0.4, color=PAGE_BG),
                    colorbar=dict(title=dict(text=cbar, font=dict(color=INK_2)),
                                  tickfont=dict(color=INK_2), thickness=12, len=0.75)),
        customdata=np.stack([d["place"], d["mag"], d["depth"], d["time"].dt.strftime("%Y-%m-%d %H:%M UTC"),
                             d["region"]], axis=-1),
        hovertemplate="<b>M%{customdata[1]:.1f}</b> - %{customdata[0]}<br>%{customdata[3]}"
                      "<br>Depth: %{customdata[2]:.0f} km<br>Region: %{customdata[4]}<extra></extra>"))
    geo = dict(_GEO, projection_type=projection)
    fig.update_layout(geo=geo)
    fig = _layout(fig, f"Global earthquake map - {len(d):,} strongest events shown "
                       f"(size = magnitude, colour = {'depth' if color_by == 'depth' else 'magnitude'})",
                  height=560, legend=False)
    fig.update_layout(margin=dict(l=0, r=0, t=50, b=0))
    return fig


def hotspot_grid_map(grid: pd.DataFrame, cell_deg: float) -> go.Figure:
    """Every occupied grid cell drawn as one marker: size & colour = event count."""
    g = grid.sort_values("events")
    size = 4 + np.sqrt(g["events"] / g["events"].max()) * 26
    fig = go.Figure(go.Scattergeo(
        lat=g["cell_lat"], lon=g["cell_lon"], mode="markers",
        marker=dict(size=size, color=g["events"], colorscale=COUNT_SCALE, opacity=0.85,
                    line=dict(width=0.3, color=PAGE_BG),
                    colorbar=dict(title=dict(text="Events / cell", font=dict(color=INK_2)),
                                  tickfont=dict(color=INK_2), thickness=12, len=0.75)),
        customdata=np.stack([g["region"], g["events"], g["mean_mag"], g["max_mag"],
                             g["median_depth"]], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>Cell centre: %{lat:.0f}°, %{lon:.0f}°"
                      "<br>Events: %{customdata[1]:,}<br>Mean M: %{customdata[2]:.2f}"
                      "<br>Max M: %{customdata[3]:.1f}<br>Median depth: %{customdata[4]:.0f} km"
                      "<extra></extra>"))
    fig.update_layout(geo=_GEO)
    fig = _layout(fig, f"Hotspot grid - events per {cell_deg:g}°×{cell_deg:g}° cell",
                  height=560, legend=False)
    fig.update_layout(margin=dict(l=0, r=0, t=50, b=0))
    return fig


def density_heatmap_map(df: pd.DataFrame) -> go.Figure:
    """Kernel-density style heatmap on a dark basemap (needs internet for map tiles)."""
    fig = go.Figure(go.Densitymap(
        lat=df["latitude"], lon=df["longitude"], radius=6,
        colorscale=[[0, "rgba(51,140,237,0)"], [0.2, "#1b64be"], [0.5, "#338ced"],
                    [0.8, "#fb8b24"], [1, "#ffd166"]],
        colorbar=dict(title=dict(text="Density", font=dict(color=INK_2)),
                      tickfont=dict(color=INK_2), thickness=12),
        hoverinfo="skip"))
    fig.update_layout(map=dict(style="carto-darkmatter", zoom=0.6, center=dict(lat=10, lon=150)))
    fig = _layout(fig, "Earthquake density heatmap (drag to pan, scroll to zoom)", height=560,
                  legend=False)
    fig.update_layout(margin=dict(l=0, r=0, t=50, b=0))
    return fig


ESRI_IMAGERY = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
ESRI_ATTRIBUTION = "Imagery © Esri, Maxar, Earthstar Geographics"


def satellite_event_map(d: pd.DataFrame, color_by: str = "mag", height: int = 620,
                        basemap: str = "satellite") -> go.Figure:
    """Tile-based map (pan / scroll-zoom / box & lasso select) on satellite imagery.
    `d` should already be limited to the events to draw. customdata[5] carries the
    event id so a map selection can be linked back to the dataset."""
    d = d.sort_values("mag")  # strongest drawn last = on top
    size = 4 + (d["mag"] - 4.5).clip(lower=0) ** 1.5 * 3.2
    if color_by == "depth":
        color, scale, cbar, cmin, cmax = d["depth"], DEPTH_SCALE, "Depth (km)", 0, 700
    else:
        color, scale, cbar, cmin, cmax = d["mag"], MAG_SCALE, "Magnitude", 4.5, max(8.0, float(d["mag"].max()))
    fig = go.Figure(go.Scattermap(
        lat=d["latitude"], lon=d["longitude"], mode="markers",
        marker=dict(size=size, color=color, colorscale=scale, cmin=cmin, cmax=cmax, opacity=0.85,
                    colorbar=dict(title=dict(text=cbar, font=dict(color=INK_2)),
                                  tickfont=dict(color=INK_2), thickness=12, len=0.7,
                                  bgcolor="rgba(10,18,34,0.6)")),
        customdata=np.stack([d["place"], d["mag"], d["depth"],
                             d["time"].dt.strftime("%Y-%m-%d %H:%M UTC"), d["region"], d["id"]], axis=-1),
        hovertemplate="<b>M%{customdata[1]:.1f}</b> - %{customdata[0]}<br>%{customdata[3]}"
                      "<br>Depth: %{customdata[2]:.0f} km<br>Region: %{customdata[4]}<extra></extra>",
        selected=dict(marker=dict(opacity=1)),
        unselected=dict(marker=dict(opacity=0.25))))
    if basemap == "satellite":
        map_layout = dict(style="white-bg", layers=[dict(
            below="traces", sourcetype="raster", sourceattribution=ESRI_ATTRIBUTION,
            source=[ESRI_IMAGERY])])
    else:
        map_layout = dict(style="carto-darkmatter")
    map_layout.update(center=dict(lat=8, lon=160), zoom=0.85)
    fig.update_layout(map=map_layout, dragmode="pan", uirevision="explorer")
    fig = _layout(fig, "", height=height, legend=False)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    return fig


# =========================================================================== #
# Correlation charts
# =========================================================================== #
def correlation_heatmap(cm: pd.DataFrame, title: str) -> go.Figure:
    labels = [CORR_LABELS.get(c, c) for c in cm.columns]
    z = cm.values
    fig = go.Figure(go.Heatmap(
        z=z, x=labels, y=labels, zmin=-1, zmax=1, colorscale=DIVERGING,
        text=np.round(z, 2), texttemplate="%{text:.2f}", textfont=dict(color=INK, size=11),
        xgap=2, ygap=2,
        colorbar=dict(title=dict(text="r", font=dict(color=INK_2)), tickfont=dict(color=INK_2),
                      thickness=12),
        hovertemplate="%{y} vs %{x}<br>r = %{z:.3f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False)
    return _layout(fig, title, height=460, legend=False)


def mag_depth_scatter(df: pd.DataFrame, max_points: int = 6000, seed: int = 42) -> go.Figure:
    """Scatter of magnitude vs depth. A random sample keeps the browser fast;
    the correlation numbers shown next to it use ALL filtered events."""
    d = df.sample(min(len(df), max_points), random_state=seed) if len(df) > max_points else df
    fig = go.Figure()
    for cat, color in DEPTH_COLORS.items():
        s = d[d["depth_category"] == cat]
        if s.empty:
            continue
        fig.add_trace(go.Scattergl(
            x=s["mag"] + np.random.default_rng(seed).uniform(-0.04, 0.04, len(s)),  # jitter
            y=s["depth"], mode="markers", name=cat,
            marker=dict(color=color, size=5, opacity=0.55),
            customdata=np.stack([s["place"], s["mag"]], axis=-1),
            hovertemplate="<b>M%{customdata[1]:.1f}</b>, %{y:.0f} km<br>%{customdata[0]}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    note = f"random sample of {len(d):,} of {len(df):,} events · small jitter on x" \
        if len(d) < len(df) else "small horizontal jitter added for readability"
    fig.add_annotation(text=note, xref="paper", yref="paper", x=0, y=-0.2, showarrow=False,
                       font=dict(color=INK_2, size=11), xanchor="left")
    return _layout(fig, "Magnitude vs depth (depth increases downward)", "Magnitude", "Depth (km)",
                   height=460)


def gutenberg_richter_plot(gr: dict) -> go.Figure:
    t = gr["table"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=t["magnitude"], y=t["cumulative_n"], mode="markers", name="Observed N(≥M)",
        marker=dict(color=MAG_ACCENT, size=8),
        customdata=t["n_in_bin"],
        hovertemplate="M ≥ %{x:.1f}: %{y:,} events<br>exactly M%{x:.1f}: %{customdata:,}<extra></extra>"))
    fit = 10 ** (gr["a_value"] - gr["b_value_lsq"] * t["magnitude"])
    fig.add_trace(go.Scatter(
        x=t["magnitude"], y=fit, mode="lines",
        name=f"Fit: log₁₀N = {gr['a_value']:.2f} − {gr['b_value_lsq']:.2f}·M",
        line=dict(color=INK, width=2, dash="dash"), hoverinfo="skip"))
    fig.update_yaxes(type="log")
    return _layout(fig, "Magnitude vs frequency (Gutenberg-Richter)", "Magnitude M",
                   "Number of events with magnitude ≥ M (log)", height=420)


def depth_by_zone_box(bs: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    bs = bs.sort_values("median")
    for _, r in bs.iterrows():
        fig.add_trace(go.Box(
            name=r["zone"], x=[r["zone"]], q1=[r["q1"]], median=[r["median"]], q3=[r["q3"]],
            lowerfence=[r["lowerfence"]], upperfence=[r["upperfence"]], mean=[r["mean"]],
            marker=dict(color=DEPTH_COLORS[DEPTH_LABELS[1]]),
            line=dict(color=DEPTH_COLORS[DEPTH_LABELS[1]], width=1.5),
            fillcolor=_alpha(DEPTH_COLORS[DEPTH_LABELS[1]], 0.3), boxpoints=False, orientation="v"))
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, "Depth distribution by geographical zone", None, "Depth (km)",
                   height=440, legend=False)


def crosstab_heatmap(ct: pd.DataFrame) -> go.Figure:
    """Row-normalised: within each depth class, what % falls in each magnitude class."""
    pct = ct.div(ct.sum(axis=0), axis=1) * 100
    fig = go.Figure(go.Heatmap(
        z=pct.values, x=[str(c) for c in pct.columns], y=[str(i) for i in pct.index],
        colorscale=[[0, "#1a2742"], [0.35, "#e0263a"], [0.7, "#fb8b24"], [1, "#ffd166"]], zmin=0,
        text=ct.values, texttemplate="%{z:.1f}%<br>(%{text:,})", textfont=dict(size=11),
        xgap=2, ygap=2,
        colorbar=dict(title=dict(text="% of depth class", font=dict(color=INK_2)),
                      tickfont=dict(color=INK_2), thickness=12),
        hovertemplate="%{y} within %{x}: %{z:.2f}%<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, "Magnitude class share within each depth class", "Depth class",
                   None, height=400, legend=False)


def month_hour_heatmap(df: pd.DataFrame) -> go.Figure:
    ct = pd.crosstab(df["month"], df["hour"]).reindex(index=range(1, 13), columns=range(24), fill_value=0)
    fig = go.Figure(go.Heatmap(
        z=ct.values, x=list(range(24)), y=MONTH_NAMES, colorscale=COUNT_SCALE, xgap=1, ygap=1,
        colorbar=dict(title=dict(text="Events", font=dict(color=INK_2)), tickfont=dict(color=INK_2),
                      thickness=12),
        hovertemplate="%{y}, %{x}:00 UTC<br>Events: %{z:,}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, "Month × hour-of-day activity", "Hour (UTC)", None, height=400, legend=False)
