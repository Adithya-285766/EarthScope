# EarthScope - Key Findings (computed)

_Every number in this file was produced by `src/generate_report_assets.py` from `data/cleaned_earthquake_data.csv`. Re-run the script after re-downloading the data and the numbers update automatically._

## 1. Overview

- Events analysed: **181,590** (global, M4.5+, 2000-01-01 to 2025-12-31)
- Average magnitude: **4.83**; maximum: **M9.1** (2004 Sumatra - Andaman Islands Earthquake, 2004-12-26)
- Average depth: **64.1 km**; median depth: **30.0 km**
- Most active year: **2011** (9,584 events)
- Most active region: **Indonesia** (22,231 events); most active zone: **Asia** (72,639)
- Distinct regions: 318

## 2. Findings (auto-generated sentences)

1. **Most active year** - 2011 recorded the most events (9,584), versus an average of 6,984 per year across 26 years.
2. **Change in activity over time** - Yearly event counts show a statistically significant upward trend (Spearman rho = 0.58, p = 0.002); the linear fit changes by +92.9 events/year (R² = 0.34). For M6+ events alone the trend is rho = -0.46 (p = 0.019), and mean magnitude changes by -0.0035/year (rho = -0.76). A rising count of small events with a falling mean magnitude is consistent with improved detection by growing seismic networks, so it should not be read as the Earth becoming more active.
3. **Peak month** - The single busiest month was 2011-03 with 2,401 events; its largest event was M9.1 (2011 Great Tohoku Earthquake, Japan). Large mainshocks are followed by many aftershocks, which produces these spikes.
4. **Most active regions** - Indonesia, Japan, Papua New Guinea are the three most active regions, together accounting for 27.0% of all events. Asia is the most active geographical zone (40.0% of events).
5. **Activity is highly concentrated** - Only 21.8% of the 2°x2° cells covering the globe recorded any event, and the busiest 10% of those cells contain 73.9% of all events - seismicity is concentrated along plate boundaries rather than spread evenly.
6. **Most common magnitude range** - M4.5-4.9 is the most common range (74.4% of events). Only 2.13% of events are M6.0 or stronger.
7. **Magnitude vs frequency** - Frequency drops roughly 12x for every +1 magnitude (Gutenberg-Richter b-value ≈ 1.08 least-squares, 1.15 max-likelihood; log-linear fit R² = 0.998).
8. **Depth profile** - 79.1% of events are shallow (< 70 km) and 4.6% are deep (> 300 km). Median depth is 30.0 km while the mean is 64.1 km - a right-skewed distribution pulled up by deep events.
9. **Magnitude vs depth** - The correlation between magnitude and depth is negligible (Pearson r = -0.035, Spearman rho = -0.074). Depth explains only 0.12% of the variation in magnitude: with this many events even tiny correlations are 'significant' (p < 0.001), so the effect size is what matters.

## 3. Trend analysis

| year | events | mean_mag | max_mag | m6_plus | yoy_change_pct | z_score |
|---|---|---|---|---|---|---|
| 2000 | 5,010 | 4.889 | 8.0 | 160 | +0.0 | -1.62 |
| 2001 | 4,680 | 4.877 | 8.4 | 137 | -6.6 | -1.89 |
| 2002 | 4,963 | 4.854 | 7.9 | 139 | +6.0 | -1.66 |
| 2003 | 5,135 | 4.860 | 8.2 | 154 | +3.5 | -1.52 |
| 2004 | 6,182 | 4.852 | 9.1 | 157 | +20.4 | -0.66 |
| 2005 | 7,877 | 4.818 | 8.6 | 150 | +27.4 | +0.73 |
| 2006 | 7,075 | 4.841 | 8.3 | 153 | -10.2 | +0.07 |
| 2007 | 7,274 | 4.874 | 8.4 | 196 | +2.8 | +0.24 |
| 2008 | 6,307 | 4.867 | 7.9 | 179 | -13.3 | -0.56 |
| 2009 | 6,053 | 4.890 | 8.1 | 160 | -4.0 | -0.76 |
| 2010 | 7,214 | 4.882 | 8.8 | 174 | +19.2 | +0.19 |
| 2011 | 9,584 | 4.858 | 9.1 | 207 | +32.9 | +2.13 |
| 2012 | 7,188 | 4.823 | 8.6 | 133 | -25.0 | +0.17 |
| 2013 | 7,209 | 4.809 | 8.3 | 142 | +0.3 | +0.18 |
| 2014 | 8,332 | 4.787 | 8.2 | 155 | +15.6 | +1.10 |
| 2015 | 7,152 | 4.801 | 8.3 | 146 | -14.2 | +0.14 |
| 2016 | 7,438 | 4.803 | 7.9 | 147 | +4.0 | +0.37 |
| 2017 | 6,371 | 4.813 | 8.2 | 110 | -14.3 | -0.50 |
| 2018 | 7,509 | 4.808 | 8.2 | 134 | +17.9 | +0.43 |
| 2019 | 7,210 | 4.804 | 8.0 | 145 | -4.0 | +0.19 |
| 2020 | 6,507 | 4.800 | 7.8 | 121 | -9.8 | -0.39 |
| 2021 | 8,958 | 4.812 | 8.2 | 157 | +37.7 | +1.62 |
| 2022 | 7,765 | 4.791 | 7.6 | 127 | -13.3 | +0.64 |
| 2023 | 7,641 | 4.805 | 7.8 | 147 | -1.6 | +0.54 |
| 2024 | 6,397 | 4.793 | 7.5 | 99 | -16.3 | -0.48 |
| 2025 | 8,559 | 4.810 | 8.8 | 145 | +33.8 | +1.29 |

- Trend in yearly counts: slope +92.9 events/year, R² = 0.339, Pearson p = 0.002; Spearman rho = 0.581 (p = 0.002)
- Trend in M6+ counts: Spearman rho = -0.456 (p = 0.019)
- Trend in mean magnitude: -0.0035/year, Spearman rho = -0.760 (p < 0.001)
- High-activity years (z > 1): 2011 (9,584, z = +2.13), 2014 (8,332, z = +1.10), 2021 (8,958, z = +1.62), 2025 (8,559, z = +1.29)

Busiest months:

| month | events | max_mag | largest event |
|---|---|---|---|
| 2011-03 | 2,401 | 9.1 | 2011 Great Tohoku Earthquake, Japan |
| 2025-07 | 1,321 | 8.8 | 2025 Kamchatka Peninsula, Russia Earthquake |
| 2021-08 | 1,307 | 8.1 | 2021 South Sandwich Islands Earthquake |
| 2021-03 | 1,262 | 8.1 | 2021 Kermadec Islands, New Zealand Earthquake |
| 2005-01 | 1,231 | 6.8 | central Mid-Atlantic Ridge |

Month-of-year profile (events per day normalises for month length):

| month_name | events | events_per_day |
|---|---|---|
| Jan | 15,325 | 19.01 |
| Feb | 14,152 | 19.27 |
| Mar | 16,905 | 20.97 |
| Apr | 15,317 | 19.64 |
| May | 14,261 | 17.69 |
| Jun | 13,583 | 17.41 |
| Jul | 14,933 | 18.53 |
| Aug | 15,163 | 18.81 |
| Sep | 15,046 | 19.29 |
| Oct | 15,093 | 18.73 |
| Nov | 15,696 | 20.12 |
| Dec | 16,116 | 20.00 |

- Hour-of-day chi-square test: chi2 = 343.0, dof = 23, p < 0.001; busiest hour is +9.1% and quietest -6.8% vs the mean (note: aftershocks are not independent, so the p-value is approximate).

## 4. Distribution analysis

Magnitude classes:

| mag_category | events | percent |
|---|---|---|
| Light (4.5-4.9) | 135,132 | 74.42 |
| Moderate (5.0-5.9) | 42,584 | 23.45 |
| Strong (6.0-6.9) | 3,487 | 1.92 |
| Major (7.0-7.9) | 359 | 0.20 |
| Great (8.0+) | 28 | 0.02 |

- Most common 0.5-wide range: **M4.5-4.9** (74.4%); modal value M4.5 (40,834 events)

Depth classes (Shallow 0-70 km, Intermediate 70-300 km, Deep 300-700 km):

| depth_category | events | percent |
|---|---|---|
| Shallow (0-70 km) | 143,578 | 79.07 |
| Intermediate (70-300 km) | 29,611 | 16.31 |
| Deep (300-700 km) | 8,401 | 4.63 |

Top 15 regions:

| region | zone | events | percent | mean_mag | max_mag | median_depth |
|---|---|---|---|---|---|---|
| Indonesia | Asia | 22,231 | 12.24 | 4.82 | 9.1 | 33.0 |
| Japan | Asia | 16,221 | 8.93 | 4.80 | 9.1 | 33.0 |
| Papua New Guinea | Oceania & Pacific Islands | 10,581 | 5.83 | 4.85 | 8.0 | 35.0 |
| Philippines | Asia | 8,946 | 4.93 | 4.79 | 7.6 | 36.3 |
| Tonga | Oceania & Pacific Islands | 8,227 | 4.53 | 4.84 | 8.0 | 33.0 |
| Fiji | Oceania & Pacific Islands | 6,937 | 3.82 | 4.78 | 8.2 | 532.5 |
| Russia | Asia | 6,439 | 3.55 | 4.83 | 8.8 | 35.0 |
| Chile | South America | 6,300 | 3.47 | 4.85 | 8.8 | 35.0 |
| Vanuatu | Oceania & Pacific Islands | 5,686 | 3.13 | 4.87 | 7.8 | 35.0 |
| Kermadec Islands | Oceania & Pacific Islands | 5,232 | 2.88 | 4.81 | 7.6 | 10.0 |
| South Sandwich Islands | Antarctic & Southern Ocean | 5,230 | 2.88 | 4.84 | 8.1 | 33.0 |
| United States | North America | 4,980 | 2.74 | 4.91 | 8.2 | 26.4 |
| Mid-Atlantic Ridge | Mid-Ocean Ridges & Open Ocean | 4,630 | 2.55 | 4.83 | 7.1 | 10.0 |
| New Zealand | Oceania & Pacific Islands | 4,441 | 2.45 | 4.82 | 8.1 | 25.7 |
| Solomon Islands | Oceania & Pacific Islands | 4,355 | 2.40 | 4.87 | 8.1 | 29.9 |

Geographical zones:

| zone | events | mean_mag | max_mag | median_depth | m6_plus | percent |
|---|---|---|---|---|---|---|
| Asia | 72,639 | 4.81 | 9.1 | 33.0 | 1,387 | 40.00 |
| Oceania & Pacific Islands | 54,772 | 4.83 | 8.2 | 35.0 | 1,262 | 30.16 |
| South America | 14,258 | 4.84 | 8.8 | 37.0 | 367 | 7.85 |
| Mid-Ocean Ridges & Open Ocean | 13,024 | 4.85 | 8.6 | 10.0 | 189 | 7.17 |
| North America | 8,118 | 4.90 | 8.2 | 21.1 | 287 | 4.47 |
| Antarctic & Southern Ocean | 8,077 | 4.88 | 8.1 | 10.0 | 169 | 4.45 |
| Central America & Caribbean | 4,549 | 4.83 | 7.7 | 33.0 | 129 | 2.51 |
| Europe | 3,803 | 4.78 | 7.0 | 10.0 | 59 | 2.09 |
| Africa | 2,350 | 4.78 | 7.0 | 10.0 | 25 | 1.29 |

Top 10 hotspot cells (2° x 2°):

| rank | region | cell_lat | cell_lon | events | share_pct | mean_mag | max_mag |
|---|---|---|---|---|---|---|---|
| 1 | Papua New Guinea | -5 | +153 | 2,182 | 1.20 | 4.84 | 7.9 |
| 2 | Kermadec Islands | -29 | -177 | 1,879 | 1.03 | 4.86 | 8.1 |
| 3 | Japan | +37 | +141 | 1,684 | 0.93 | 4.83 | 7.9 |
| 4 | Indonesia | +1 | +127 | 1,664 | 0.92 | 4.82 | 7.5 |
| 5 | Papua New Guinea | -7 | +155 | 1,662 | 0.92 | 4.86 | 7.9 |
| 6 | Indonesia | +3 | +127 | 1,502 | 0.83 | 4.79 | 7.2 |
| 7 | New Zealand | -31 | -177 | 1,473 | 0.81 | 4.81 | 7.0 |
| 8 | Kermadec Islands | -33 | -179 | 1,445 | 0.80 | 4.78 | 6.6 |
| 9 | Vanuatu | -15 | +167 | 1,409 | 0.78 | 4.84 | 7.2 |
| 10 | Japan | +37 | +143 | 1,380 | 0.76 | 4.80 | 7.3 |

- 3,524 of 16,200 cells (21.8%) contain at least one event; the busiest 10% of occupied cells hold 73.9% of all events.

## 5. Correlation analysis

Pearson matrix:

| variable | mag | depth | latitude | abs_latitude | longitude | year | hour |
|---|---|---|---|---|---|---|---|
| mag | 1.00 | -0.04 | -0.03 | 0.01 | -0.02 | -0.06 | -0.00 |
| depth | -0.04 | 1.00 | -0.12 | -0.11 | -0.14 | -0.03 | 0.01 |
| latitude | -0.03 | -0.12 | 1.00 | 0.14 | 0.28 | -0.03 | -0.01 |
| abs_latitude | 0.01 | -0.11 | 0.14 | 1.00 | -0.19 | 0.08 | -0.01 |
| longitude | -0.02 | -0.14 | 0.28 | -0.19 | 1.00 | -0.04 | -0.01 |
| year | -0.06 | -0.03 | -0.03 | 0.08 | -0.04 | 1.00 | -0.00 |
| hour | -0.00 | 0.01 | -0.01 | -0.01 | -0.01 | -0.00 | 1.00 |

Spearman matrix:

| variable | mag | depth | latitude | abs_latitude | longitude | year | hour |
|---|---|---|---|---|---|---|---|
| mag | 1.00 | -0.07 | -0.04 | 0.01 | -0.00 | -0.07 | -0.00 |
| depth | -0.07 | 1.00 | -0.04 | -0.18 | 0.06 | -0.12 | 0.01 |
| latitude | -0.04 | -0.04 | 1.00 | 0.09 | 0.24 | -0.03 | -0.01 |
| abs_latitude | 0.01 | -0.18 | 0.09 | 1.00 | -0.15 | 0.08 | -0.00 |
| longitude | -0.00 | 0.06 | 0.24 | -0.15 | 1.00 | -0.03 | -0.01 |
| year | -0.07 | -0.12 | -0.03 | 0.08 | -0.03 | 1.00 | -0.00 |
| hour | -0.00 | 0.01 | -0.01 | -0.00 | -0.01 | -0.00 | 1.00 |

| Pair | Pearson r | p | Spearman rho | p | Strength |
|---|---:|---:|---:|---:|---|
| Magnitude vs depth | -0.035 | < 0.001 | -0.074 | < 0.001 | negligible |
| abs(latitude) vs depth | -0.107 | < 0.001 | -0.177 | < 0.001 | weak |
| Year vs depth | -0.028 | < 0.001 | -0.118 | < 0.001 | weak |

- Gutenberg-Richter: log10 N(>=M) = 10.10 - 1.081 M (r = -0.9988, R² = 0.9977); maximum-likelihood b = 1.147
- Kruskal-Wallis (depth across 9 zones): H = 25,286, p < 0.001, epsilon² = 0.139
- Chi-square (magnitude class x depth class): chi2 = 815.3, dof = 8, p < 0.001, Cramér's V = 0.047

Magnitude by depth class:

| depth_category | events | mean_mag | median_mag | share_m6_plus |
|---|---|---|---|---|
| Shallow (0-70 km) | 143,578 | 4.840 | 4.7 | 2.13 |
| Intermediate (70-300 km) | 29,611 | 4.780 | 4.7 | 1.73 |
| Deep (300-700 km) | 8,401 | 4.808 | 4.6 | 3.54 |
