# EarthScope – Global Earthquake Pattern and Seismic Activity Analytics

### Data Analytics and Visualization – Mini Project (Lab AAT) Report

---

## 1. Project Title and Team Details

| | |
|---|---|
| **Project title** | EarthScope – Global Earthquake Pattern and Seismic Activity Analytics |
| **Application** | EarthScope – Global Earthquake Intelligence Dashboard |
| **Course** | Data Analytics and Visualization (Lab AAT) |
| **Programme** | B.E. – Artificial Intelligence and Machine Learning, 3rd year |
| **Team member(s)** | _Name – USN_ |
| | _Name – USN_ |
| **Guide** | _Faculty name_ |
| **Institution** | _College name_ |
| **Academic year** | _2026–27_ |

---

## 2. Problem Statement

Earthquakes are among the most destructive natural hazards. Agencies such as the USGS record every
significant event worldwide, but the raw catalogue is a long list of more than 180,000 rows of times,
coordinates, magnitudes and depths. In that form it is hard for students, planners or the public to
answer simple questions:

- Where do earthquakes happen most often, and how concentrated is the activity?
- Has global seismic activity changed between 2000 and 2025?
- How are magnitudes and depths distributed, and are they related?
- Which countries, regions and zones are the most active?

**Problem:** turn the raw global earthquake catalogue into clean, structured data and present
statistically sound, easy-to-explore insights through visual analytics and an interactive dashboard.

The project is **descriptive analytics only**. It does not attempt to predict earthquakes.

---

## 3. Objectives

1. Collect authentic global earthquake records from the USGS Earthquake Catalog.
2. Build a documented preprocessing pipeline: missing values, duplicates, invalid values, inconsistent
   records, datetime conversion and feature engineering.
3. Identify **temporal trends** (yearly, monthly, weekly, hourly) and periods of high activity.
4. Analyse the **distribution** of magnitude, depth and geography, and locate hotspots.
5. Measure **relationships** between magnitude, depth, frequency, location and time using Pearson and
   Spearman correlation, with significance and effect size.
6. Build an **interactive global map** and a filterable **Streamlit dashboard** that applies Gestalt
   principles.
7. Generate **data-driven findings** automatically, with no hard-coded results.

---

## 4. Dataset Description and Source

### 4.1 Source

| Item | Value |
|---|---|
| Provider | U.S. Geological Survey (USGS), Earthquake Hazards Program |
| Catalogue | ANSS Comprehensive Earthquake Catalog (ComCat) |
| Access method | FDSN Event Web Service – `https://earthquake.usgs.gov/fdsnws/event/1/query` (CSV format) |
| Query | `minmagnitude=4.5`, `starttime=2000-01-01`, `endtime=2026-01-01`, global, `orderby=time-asc` |
| Download script | `src/data_collection.py` (52 half-year requests, because the API returns at most 20,000 rows per call) |
| Download date | December 2026 |
| Licence | U.S. public domain |

**Why magnitude ≥ 4.5?** USGS considers its worldwide catalogue reasonably complete from about M4.5.
Smaller events are recorded far more often where sensor networks are dense (USA, Japan, Europe). Including
them would make those regions look artificially active. M4.5+ gives a fair global comparison.

### 4.2 Size and time range

| | Rows | Columns |
|---|---:|---:|
| Raw dataset | 181,683 | 22 |
| Cleaned dataset | 181,590 | 29 |

Time range: **1 January 2000 – 31 December 2025** (UTC), 26 complete years.

### 4.3 Attributes used

| Attribute | Type | Meaning |
|---|---|---|
| `id` | text | Unique USGS event ID |
| `time` | datetime (UTC) | Origin time of the earthquake |
| `latitude`, `longitude` | float (degrees) | Epicentre location |
| `depth` | float (km) | Depth of the hypocentre below the surface |
| `mag` | float | Magnitude |
| `magType` | text | Magnitude method (mb = body-wave, mww/mwc/mwr = moment magnitude, ml, ms, …) |
| `place` | text | Human-readable location, e.g. "98 km SSE of Perryville, Alaska" |
| `type` | text | Event type (earthquake, explosion, volcanic eruption, …) |
| `status`, `net` | text | Review status and contributing network |

The 11 other raw columns (`nst`, `gap`, `dmin`, `rms`, `horizontalError`, `depthError`, `magError`,
`magNst`, `updated`, `locationSource`, `magSource`) are network-quality measurements and metadata. They are
not needed for the analysis and were dropped (see 5.2).

---

## 5. Data Preprocessing Methods

All steps are implemented in `src/data_cleaning.py`. Each step logs its row counts, and the full log is
written to `report/data_quality_report.md`.

### 5.1 Data understanding

- `raw.info()` showed numeric types for coordinates, depth and magnitude, and **text** for `time`, so it
  had to be converted.
- The core analytical fields (`time`, `latitude`, `longitude`, `depth`, `mag`, `place`, `type`) had
  **no missing values**.
- The auxiliary columns had a lot of missing data, for example `horizontalError` 53.6%, `magError` 50.4%,
  `dmin` 49.6% and `nst` 37.1%.

### 5.2 Cleaning pipeline and results

| # | Step | Rule | Rows removed |
|---:|---|---|---:|
| 1 | Exact duplicates / repeated IDs | `drop_duplicates()` on all columns and on `id` | 0 |
| 2 | Drop auxiliary columns | 11 metadata / network-quality columns not used in the analysis (several are 31–54% empty, e.g. `horizontalError`, `magError`, `dmin`, `nst`, `depthError`) | 0 (columns only) |
| 3 | Timestamp conversion | ISO-8601 text → timezone-aware UTC `datetime64` | 0 unparseable |
| 4 | Missing values | Rows missing lat/lon/depth/mag are dropped, because inventing coordinates or magnitudes would fabricate data. Missing text fields are filled with "Unknown" | 0 |
| 5 | Non-earthquake events | Keep `type == "earthquake"`; removed 71 volcanic eruptions, 5 nuclear explosions, 2 explosions, 2 landslides, 1 rock burst, 1 mine collapse | **82** |
| 6 | Invalid coordinates | latitude ∈ [−90, 90], longitude ∈ [−180, 180] | 0 |
| 7 | Invalid magnitude | magnitude ∈ [4.5, 10] (one event had been revised below 4.5 after the query) | **1** |
| 8 | Depth validation | 12 slightly negative depths (hypocentre above the sea-level reference) **set to 0 km**, not deleted; depth > 800 km would be removed (none found) | 0 |
| 9 | Inconsistent records | The same quake reported by two networks under different IDs (e.g. `us` and `ak`): < 2 s apart **and** < 0.2° apart. The USGS `us` solution is kept | **10** |
| 10 | Standardisation | `magType` lower-cased ("Md" and "md" become one value); text trimmed | 0 |

**Result:** 181,683 → **181,590 rows**, with **0 missing values** in every column after cleaning.

### 5.3 Feature engineering

| New column | How it is derived |
|---|---|
| `year`, `month`, `month_name`, `day`, `hour`, `day_of_week`, `quarter`, `year_month`, `date` | From the UTC timestamp |
| `mag_category` | Light 4.5–4.9 · Moderate 5.0–5.9 · Strong 6.0–6.9 · Major 7.0–7.9 · Great 8.0+ |
| `depth_category` | Shallow 0–70 km · Intermediate 70–300 km · Deep 300–700 km (USGS definition) |
| `region` | Country / area parsed from `place`. Directional prefixes are removed ("south of the Fiji Islands" → "Fiji"), and aliases are merged ("CA", "California", "Alaska" → "United States") |
| `zone` | Continent / ocean zone from a region lookup table. Ocean features (ridges, rises, seas) are labelled by keyword. 10 remaining events use a latitude/longitude fallback |
| `energy_joules` | Gutenberg–Richter energy relation log₁₀E = 1.5M + 4.8 |
| `abs_latitude`, `hemisphere` | Distance from the equator; N/S hemisphere |
| `depth_adjusted` | Flag for the 12 depths set to 0 km |

---

## 6. Data Analytics and Visualization Techniques

### 6.1 Methodology and workflow

```mermaid
flowchart LR
    A[USGS FDSN API<br/>CSV, M4.5+, 2000-2025] --> B[data_collection.py<br/>raw_earthquake_data.csv]
    B --> C[data_cleaning.py<br/>10-step pipeline + quality report]
    C --> D[cleaned_earthquake_data.csv]
    D --> E[analysis.py<br/>trend · distribution · correlation · geography]
    E --> F[Notebook<br/>EDA + interpretation]
    E --> G[generate_report_assets.py<br/>figures + key_findings.md]
    E --> H[app.py<br/>Streamlit dashboard]
    H --> I[Filters → live KPIs, charts, findings, CSV export]
```

Text version of the workflow:

```
USGS API ──► Collection ──► Raw CSV ──► Cleaning & feature engineering ──► Clean CSV
                                                                             │
                     ┌───────────────────────────────┬───────────────────────┤
                     ▼                               ▼                       ▼
              Jupyter notebook               Report figures +          Streamlit dashboard
              (EDA, statistics)              computed findings         (filters → live analytics)
```

A design decision that matters: **one analysis module (`src/analysis.py`) feeds the notebook, the report
and the dashboard.** Every number therefore comes from the same code, and nothing is typed in by hand.

### 6.2 Statistical techniques

| Technique | Used for | Why this choice |
|---|---|---|
| Descriptive statistics (mean, median, quartiles, skewness) | Magnitude & depth summaries | Depth is right-skewed, so the median is reported alongside the mean |
| Z-score of yearly counts | Flag high-activity years (z > 1) | Simple, explainable threshold |
| Linear regression (`scipy.stats.linregress`) | Slope of yearly counts / mean magnitude over time | Gives events-per-year change and R² |
| Spearman rank correlation test | Monotonic trend over time; skewed variables | Does not assume linearity or normality |
| Pearson correlation | Linear relationships | Standard measure, compared with Spearman |
| Correlation matrices + heatmaps | 7 numeric variables | Shows all pairwise relationships at once |
| Gutenberg–Richter regression and Aki maximum-likelihood b-value | Magnitude vs frequency | The physical law that describes this relationship |
| Kruskal–Wallis H-test + ε² effect size | Depth differences between zones | Non-parametric ANOVA, suited to skewed depth |
| Chi-square test of independence + Cramér's V | Magnitude class × depth class | Association between two categorical variables |
| Chi-square goodness-of-fit | Are events uniform across 24 hours? | Tests for time-of-day patterns |
| Grid-based hotspot detection (2° × 2° cells) | Hotspots and concentration | Transparent alternative to clustering |

**Effect size vs significance.** With n ≈ 180,000, almost any non-zero correlation has p < 0.001. We
therefore interpret the **size** of r/ρ (|r| < 0.1 negligible, < 0.3 weak, < 0.5 moderate, < 0.7 strong)
and R², not only the p-value. Correlation is never interpreted as causation.

### 6.3 Visualisations (what each chart shows)

**Trend analysis (rubric criterion 2)**

| Figure | Chart type | Purpose |
|---|---|---|
| ![](figures/01_yearly_frequency.png) | Line chart + mean line + linear trend | Year-wise frequency, high-activity years labelled |
| ![](figures/02_monthly_area.png) | Area chart + 12-month rolling mean | Month-by-month activity; aftershock spikes |
| ![](figures/03_yearly_depth_stacked_area.png) | Stacked area chart | Composition of yearly totals by depth class |
| ![](figures/04_month_of_year.png) | Bar chart | Month-of-year pattern normalised per day |
| ![](figures/05_yoy_change.png) | Diverging bar chart | Year-over-year change in frequency |
| ![](figures/06_magnitude_trend.png) | Line chart + trend | Mean magnitude over time |

**Distribution analysis (rubric criterion 3)**

| Figure | Chart type | Purpose |
|---|---|---|
| ![](figures/07_magnitude_histogram.png) | Histogram (log y) | Magnitude distribution, coloured by class |
| ![](figures/08_magnitude_classes.png) | Bar chart | Low / moderate / high magnitude comparison |
| ![](figures/09_depth_histogram.png) | Histogram (log y) | Depth distribution with 70 km and 300 km thresholds |
| ![](figures/10_depth_classes.png) | Bar chart | Shallow / intermediate / deep comparison |
| ![](figures/11_box_mag_by_depth.png) | Box plot | Magnitude by depth class |
| ![](figures/12_box_depth_by_mag.png) | Box plot | Depth by magnitude class |
| ![](figures/13_top_regions.png) | Horizontal bar | Top 15 countries / regions |
| ![](figures/14_zones.png) | Horizontal bar | Events by geographical zone |
| ![](figures/15_world_map.png) | Geographic scatter map | 6,000 strongest events: plate boundaries |
| ![](figures/16_hotspot_density.png) | Hexbin density map | Hotspots |

**Correlation analysis (rubric criterion 4)**

| Figure | Chart type | Purpose |
|---|---|---|
| ![](figures/17_corr_pearson.png) | Heatmap | Pearson correlation matrix |
| ![](figures/18_corr_spearman.png) | Heatmap | Spearman correlation matrix |
| ![](figures/19_mag_vs_depth_scatter.png) | Scatter plot | Magnitude vs depth |
| ![](figures/20_gutenberg_richter.png) | Log-scale scatter + fitted line | Magnitude vs frequency |
| ![](figures/21_depth_by_zone.png) | Box plot | Depth vs geography |

### 6.4 Dashboard design and Gestalt principles

The dashboard (`app.py`) uses **Streamlit + Plotly** with a dark scientific theme.

| Gestalt principle | How it is applied |
|---|---|
| **Proximity** | The six KPI cards form one row. Related charts sit side by side, e.g. the magnitude histogram next to the magnitude-class bar chart, and the depth histogram next to the depth-class chart. |
| **Similarity** | One colour has one meaning everywhere: **blue = event counts**, **yellow → orange → red → magenta = magnitude** (hotter = stronger), **violet = depth** (darker = deeper), **red/blue = increase/decrease or positive/negative correlation**. The same category keeps the same colour in every chart. All KPI cards share one shape. |
| **Continuity** | Sections follow one reading path, A → B → C → D → E → F (overview → time → size/depth → place → relationships → conclusions), with lettered/numbered section headers. Time series all run left-to-right by year, and the depth axis always points downward like the real Earth. |
| **Closure** | Every chart sits in a bordered panel together with its interpretation note, so each question → chart → answer group reads as one complete unit. |
| **Figure–ground** | Dark navy page (#0a1222), slightly lighter panels (#111c33) and bright data marks. Gridlines are faint so the data stands out. Every mark colour was checked for ≥ 3:1 contrast against the panel. |
| **Common region** | All filters live in the sidebar, visually separate from the results they control. |

**Interactivity:** year range, date range, magnitude range, depth range, geographical zone and
country/region filters (combined with AND). A reset button and an active-filter summary bar.
Plotly tooltips on every mark, legends, a range slider on the monthly chart, map mode
(markers / hotspot grid / density) with colour and projection options (including a rotatable 3D globe),
and a **CSV download of the filtered data**. All KPIs, charts, statistics and findings are recomputed for
every filter change (results are cached for speed).

**Avoiding overcrowding:** the marker map draws only the strongest N events (user-selectable, default
4,000), the scatter plot uses a random sample, and histograms and box plots are computed in Python before
plotting. All statistics still use **every** filtered event.

---

## 7. Dashboard Screenshots

**A. Overview with KPI cards and B. Temporal analysis**

![Overview](screenshots/01_overview.png)

![Temporal analysis](screenshots/02_temporal_analysis.png)

**C. Magnitude & depth analysis**

![Magnitude and depth](screenshots/03_magnitude_depth.png)

**D. Geographical analysis – interactive map, regions, zones, hotspots**

![Geography](screenshots/04_geography.png)

**E. Correlation analysis**

![Correlation](screenshots/05_correlation.png)

**F. Insights & findings**

![Insights](screenshots/06_insights.png)

**Data & method (cleaning log, Gestalt table)**

![Data and method](screenshots/07_data_method.png)

---

## 8. Key Findings and Insights

All values below come from `report/key_findings.md`, which `src/generate_report_assets.py` generates
from the cleaned dataset (181,590 events).

### 8.1 Overview

| KPI | Value |
|---|---|
| Total events (M4.5+, 2000–2025) | **181,590** |
| Average magnitude | **4.83** |
| Maximum magnitude | **M9.1**: 2004 Sumatra–Andaman (26 Dec 2004) and 2011 Tōhoku, Japan |
| Average depth / median depth | **64.1 km / 30.0 km** |
| Most active year | **2011** (9,584 events) |
| Most active region / zone | **Indonesia** (22,231 events, 12.2%) / **Asia** (40.0%) |

### 8.2 Trends over time

1. **Most active year: 2011** with 9,584 events, against an average of 6,984 per year. It was driven by the
   M9.1 Tōhoku earthquake: **March 2011 alone had 2,401 events**, the busiest month in 26 years.
2. **High-activity years** (z > 1): 2011 (z = +2.13), 2021 (+1.62), 2025 (+1.29) and 2014 (+1.10).
   Each matches a great earthquake and its aftershocks, for example M8.8 Kamchatka in July 2025
   (1,321 events that month) and the M8.1 South Sandwich Islands and Kermadec earthquakes in 2021.
3. **Long-run change:** yearly M4.5+ counts show a significant upward trend (Spearman ρ = 0.58,
   p = 0.002; +92.9 events/year, R² = 0.34). Over the same period, **mean magnitude fell**
   (−0.0035 per year, ρ = −0.76, p < 0.001) and **M6+ counts did not rise** (ρ = −0.46, p = 0.019).
   More small events with a falling mean magnitude is consistent with **improved detection** by growing
   seismic networks, **not** a more active Earth.
4. **No meaningful seasonal or weekly pattern.** Normalised per day, months range from 17.4 (June) to
   21.0 (March) events/day. March is high because of the 2011 Tōhoku aftershocks. Weekday counts
   differ by only 3.0%.

### 8.3 Magnitude distribution

5. **M4.5–4.9 is the most common range (74.4%)**: 135,132 Light, 42,584 Moderate (23.5%),
   3,487 Strong (1.9%), 359 Major (0.20%) and 28 Great (0.02%) events. **Only 2.13% are M6.0+.**
6. **Magnitude vs frequency (Gutenberg–Richter):**
   log₁₀N(≥M) = 10.10 − 1.08·M, with **R² = 0.998** (r = −0.999). The b-value is **1.08** (least squares) /
   **1.15** (maximum likelihood): about **12× fewer events for every +1 magnitude**. This matches the
   well-known global b ≈ 1, which also confirms the cleaned data are sound.

### 8.4 Depth distribution

7. **79.1% of earthquakes are shallow** (0–70 km), 16.3% intermediate and **4.6% deep**
   (> 300 km). The most common depth bin is 10–20 km.
8. Depth is **strongly right-skewed** (mean 64.1 km vs median 30.0 km). There is a secondary peak at
   about 500–650 km from deep subducting slabs. **Fiji's median depth is 532 km**, the deepest of any
   major region.

### 8.5 Geographical distribution and hotspots

9. **Most active regions:** Indonesia (12.2%), Japan (8.9%) and Papua New Guinea (5.8%) together account
   for **27.0%** of all events, followed by the Philippines, Tonga and Fiji.
10. **Zones:** Asia 40.0%, Oceania & Pacific Islands 30.2%, South America 7.9%, Mid-Ocean Ridges 7.2%,
    North America 4.5%, while Europe (2.1%) and Africa (1.3%) are much quieter.
11. **Highly concentrated activity:** only **21.8%** of the 16,200 2°×2° cells on the globe recorded any
    event, and the busiest 10% of those cells contain **73.9% of all events**. The densest hotspot is near
    **Papua New Guinea (5°S, 153°E; 2,182 events)**, followed by the Kermadec Islands and northeast Japan.
    The map traces the Pacific Ring of Fire, the Alpine–Himalayan belt and the mid-ocean ridges, which are
    all plate boundaries.

### 8.6 Correlation

12. **Magnitude vs depth: negligible relationship.** Pearson r = −0.035 and Spearman ρ = −0.074.
    Depth explains only **0.12%** of the variation in magnitude. Both p-values are < 0.001 only because
    n is so large, so the relationship is statistically detectable but practically meaningless. The
    chi-square test of magnitude class × depth class agrees: Cramér's V = 0.047 (negligible).
    Deep events have a slightly higher share of M6+ (3.5% vs 2.1% for shallow).
13. **Depth vs geography: real differences.** Kruskal–Wallis H = 25,286, p < 0.001, ε² = 0.139.
    Subduction zones (Fiji–Tonga, Indonesia, South America) host deep events, while ridges, Europe and
    Africa have a median depth of about 10 km. |Latitude| vs depth is weak (ρ = −0.18). Year vs depth is
    weak (ρ = −0.12).
14. All other pairs in the correlation matrix are weak or negligible. The strongest is latitude vs longitude
    (ρ = 0.24), which simply reflects the geometry of plate boundaries.

---

## 9. Conclusion

EarthScope turns 181,683 raw USGS records into a clean, documented dataset of 181,590 earthquakes. It
analyses that dataset with appropriate statistical techniques and presents it through an interactive
dashboard designed with Gestalt principles.

The analysis shows that global seismicity is:

- **extremely concentrated** along plate boundaries, with 74% of events in 10% of active cells;
- **dominated by shallow, moderate events**: 79% shallow and 74% in M4.5–4.9;
- **following the Gutenberg–Richter law** almost perfectly (b ≈ 1.1, R² = 0.998);
- **bursty in time**, where peaks are aftershock sequences of great earthquakes such as Tōhoku 2011,
  rather than steady trends;
- **largely independent of depth in magnitude**, although depth depends strongly on tectonic setting.

The project covers the full analytics lifecycle: collection, cleaning, EDA, trend, distribution,
correlation, geographical analysis and interactive dashboarding. Every number is computed from real data.

**Limitations**

- Only M4.5+ events; the global catalogue is not complete for smaller events.
- Detection capability changed over 2000–2025, which affects trends in small-event counts.
- Aftershocks are dependent events, so significance tests on counts are approximate.
- Regions come from USGS place descriptions; offshore events are assigned to the nearest named area.
- Different magnitude types (mb, Mw, …) are combined, as is common in catalogue summaries.
- No prediction: patterns describe the past and do not forecast specific earthquakes.

**Future enhancements**

- Declustering (e.g. Gardner–Knopoff) to separate mainshocks from aftershocks.
- Overlay of tectonic plate-boundary data (e.g. Bird 2003 / PB2002) and distance-to-boundary analysis.
- Spatial clustering (DBSCAN / HDBSCAN) as a comparison to the grid-based hotspots.
- Automatic daily updates from the USGS real-time GeoJSON feeds.
- Region-level b-value maps and population-exposure layers.

---

## 10. References

1. U.S. Geological Survey, Earthquake Hazards Program (2017). *Advanced National Seismic System (ANSS)
   Comprehensive Catalog of Earthquake Events and Products.* https://doi.org/10.5066/F7MS3QZH
2. USGS. *FDSN Event Web Service – API Documentation.* https://earthquake.usgs.gov/fdsnws/event/1/
3. USGS. *Earthquake Catalog Search – help & glossary (magnitude types, depth, event types).*
   https://earthquake.usgs.gov/data/comcat/
4. USGS. *Determining the Depth of an Earthquake* (shallow 0–70 km, intermediate 70–300 km,
   deep 300–700 km). https://www.usgs.gov/programs/earthquake-hazards/determining-depth-earthquake
5. Gutenberg, B. & Richter, C. F. (1944). Frequency of earthquakes in California. *Bulletin of the
   Seismological Society of America*, 34(4), 185–188.
6. Aki, K. (1965). Maximum likelihood estimate of b in the formula log N = a − bM and its confidence limits.
   *Bulletin of the Earthquake Research Institute, University of Tokyo*, 43, 237–239.
7. Kanamori, H. (1977). The energy release in great earthquakes. *Journal of Geophysical Research*, 82(20),
   2981–2987.
8. Kruskal, W. H. & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *Journal of the
   American Statistical Association*, 47(260), 583–621.
9. Cohen, J. (1988). *Statistical Power Analysis for the Behavioral Sciences* (2nd ed.). Lawrence Erlbaum.
10. Wertheimer, M. (1923). Untersuchungen zur Lehre von der Gestalt II. *Psychologische Forschung*, 4,
    301–350. See also Koffka, K. (1935). *Principles of Gestalt Psychology*.
11. McKinney, W. (2010). Data structures for statistical computing in Python. *Proc. 9th Python in Science
    Conference*. pandas: https://pandas.pydata.org
12. Harris, C. R. et al. (2020). Array programming with NumPy. *Nature*, 585, 357–362.
13. Virtanen, P. et al. (2020). SciPy 1.0: fundamental algorithms for scientific computing in Python.
    *Nature Methods*, 17, 261–272.
14. Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering*,
    9(3), 90–95.
15. Waskom, M. L. (2021). seaborn: statistical data visualization. *Journal of Open Source Software*, 6(60),
    3021.
16. Plotly Technologies Inc. (2015). *Collaborative data science.* https://plotly.com/python/
17. Streamlit Inc. *Streamlit documentation.* https://docs.streamlit.io
