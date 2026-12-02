# EarthScope – Presentation & Viva Preparation Guide

This guide gives you talking points for each part of the presentation, followed by likely viva questions
with short, technically correct answers. All numbers match `report/key_findings.md`.

---

## Part 1 – Presentation flow (≈ 10 minutes, 12 slides / talking points)

### 1. Introduction (30 s)
"Our project is **EarthScope – Global Earthquake Pattern and Seismic Activity Analytics**. We took
26 years of real global earthquake records from the USGS, cleaned them, analysed trends, distributions and
correlations, and built an interactive dashboard called the *Global Earthquake Intelligence Dashboard*."

### 2. Problem statement (45 s)
- The USGS catalogue is a raw table of more than 180,000 rows, which is hard to interpret.
- Questions people ask: *Where are earthquakes most frequent? Has activity changed? How strong and how deep
  are they typically? Are magnitude and depth related?*
- Goal: turn raw records into clear, statistically valid, interactive insights.
- **We do not predict earthquakes.** This is descriptive analytics.

### 3. Why it is useful (30 s)
- Disaster-awareness and education: shows the high-risk belts clearly.
- Planners and researchers can filter by region or time and export the data.
- It demonstrates the complete data-analytics lifecycle on a real, large dataset.

### 4. Dataset (1 min)
- Source: **USGS ANSS Comprehensive Earthquake Catalog (ComCat)**, via the FDSN Event Web API.
- Global, **magnitude ≥ 4.5**, **2000–2025** → **181,683 raw records, 22 columns**.
- Why M4.5+: USGS considers the global catalogue reasonably complete from about M4.5. Smaller quakes are
  recorded unevenly (dense networks in the USA and Japan), so including them would bias the comparison.
- The API returns at most 20,000 rows per request, so we downloaded 52 half-year chunks with a Python script.

### 5. Data cleaning (1.5 min) – *rubric: Data import & preparation*
Ten logged steps (show `report/data_quality_report.md` or the *Data & method* tab):
- No exact duplicates or repeated IDs, but **10 cross-network duplicates**: the same quake reported by two
  networks under different IDs, less than 2 s and 0.2° apart. We kept the USGS solution.
- Removed **82 non-earthquakes**: 71 volcanic eruptions, 5 nuclear explosions, and others.
- **1** magnitude below 4.5 removed (it had been revised after the query).
- **12 small negative depths set to 0 km.** They mean "above sea level", so they are valid events and we
  did not delete them.
- Text timestamps converted to UTC datetime; `magType` case standardised.
- Dropped 11 auxiliary columns that we don't use (several 31–54% empty).
- Engineered: year, month, day, hour, weekday, magnitude class, depth class, region, zone, energy.
- Result: **181,590 rows × 29 columns, 0 missing values.**

### 6. Trend analysis (1.5 min) – *rubric: Trend analysis*
- Line chart: **2011 is the busiest year (9,584)** because of the M9.1 Tōhoku earthquake. **March 2011
  alone had 2,401 events.**
- High-activity years (z > 1): 2011, 2021, 2025, 2014, each linked to a great earthquake and its
  aftershocks.
- Area chart: monthly spikes are aftershock sequences.
- Counts rise (ρ = 0.58, p = 0.002), but mean magnitude falls and M6+ counts don't rise. **This points to
  better detection of small quakes, not a more active Earth.**
- No real seasonal or weekly pattern (weekdays differ by only 3%).

### 7. Distribution analysis (1.5 min) – *rubric: Distribution analysis*
- Histogram: **74.4% are M4.5–4.9**; only **2.13% are M6+**.
- Depth: **79.1% shallow**, 16.3% intermediate, 4.6% deep. The distribution is right-skewed (mean 64 km,
  median 30 km), with a second peak at 500–650 km from deep slabs.
- Box plots: magnitude boxes overlap almost completely across depth classes.
- Geography: Indonesia, Japan and PNG = 27% of events. Asia = 40%, Oceania = 30%.
- Hotspots: **the busiest 10% of active grid cells hold 74% of all events**. The top cell is near Papua
  New Guinea.

### 8. Correlation analysis (1.5 min) – *rubric: Correlation analysis*
- Pearson and Spearman heatmaps for 7 variables.
- **Magnitude vs depth: r = −0.035, ρ = −0.074 → negligible.** p < 0.001 only because n is huge; depth
  explains 0.12% of magnitude variation. *Statistically significant ≠ practically important.*
- **Magnitude vs frequency: Gutenberg–Richter** log₁₀N = 10.10 − 1.08M, R² = 0.998 → about 12× fewer
  events per +1 magnitude. This is a known physical law, which is a nice validation of our data.
- Depth vs zone: Kruskal–Wallis H = 25,286, ε² = 0.14. Depth **does** depend on tectonic setting.
- Correlation does not imply causation.

### 9. Geographical map (45 s)
- Plotly map: size = magnitude, colour = magnitude or depth, hover shows details.
- Three modes: strongest-N markers (avoids overcrowding), 2° hotspot grid, density heatmap; plus a 3D
  globe projection.
- The plate boundaries (Ring of Fire, Alpine–Himalayan belt, mid-ocean ridges) appear on their own.

### 10. Dashboard demo (1.5 min) – *rubric: Dashboard design, interactivity & communication*
Live demo script:
1. Show the KPI cards (total events, average and maximum magnitude, average depth, most active year/region).
2. Set the **magnitude slider to 7.0–9.1**: the KPIs, the charts and even the Insights text change.
3. Select **zone = South America**: the map, region chart and findings update.
4. Open the map → switch to **Hotspot grid**, then the **orthographic** globe.
5. Press **Download filtered data** to get the CSV.
6. Press **Reset all filters**.

### 11. Gestalt principles (45 s) – *rubric: Gestalt principles*
| Principle | Where |
|---|---|
| Proximity | KPI row; related charts side by side |
| Similarity | blue = counts, orange = magnitude, violet = depth, same everywhere |
| Continuity | A → F reading order; time axes left→right; depth axis points down |
| Closure | every chart and its explanation in one bordered panel |
| Figure–ground | dark navy background, lighter panels, bright data, faint grid |
| Common region | filters grouped in the sidebar |

### 12. Limitations & future work (30 s)
Limitations: M4.5+ only; detection improved over time; aftershocks are not independent; region names come
from text; mixed magnitude types; no prediction.
Future: aftershock declustering, plate-boundary overlay, DBSCAN clustering, live USGS feed, b-value maps.

---

## Part 2 – Viva questions and answers

### A. Project & dataset

**Q1. What is the objective of your project?**
To analyse global earthquake patterns (when, where, how strong, how deep) from real USGS data using
statistics and interactive visualisation. It is descriptive analytics, not prediction.

**Q2. Where did you get the data? Is it real?**
From the USGS Earthquake Catalog (ComCat) through its official FDSN Event Web Service API. The download
script `src/data_collection.py` fetches it directly, so anyone can reproduce it.

**Q3. Why did you choose magnitude 4.5 and above?**
Small earthquakes are detected much better where there are many seismometers. Below about M4.5 the global
catalogue is incomplete, so it would make the USA or Japan look more active than they are. M4.5+ is
roughly complete worldwide, which allows a fair comparison.

**Q4. How many records and which time period?**
181,683 raw records with 22 columns, covering 2000–2025. After cleaning: 181,590 records with 29 columns.

**Q5. Why did you download in chunks?**
The API returns at most 20,000 events per request, and there are about 7,000 events a year. Half-year
requests stay safely below the limit.

**Q6. What is the difference between magnitude and intensity?**
Magnitude measures the energy released at the source and is one number per earthquake. Intensity
describes the shaking felt at a particular place, so it varies with location. Our data uses magnitude.

**Q7. What are mb, mww, ml in `magType`?**
They are different methods of calculating magnitude: body-wave (mb), moment magnitude (Mw variants such as
mww, mwc, mwr) and local (ml). Moment magnitude is the most reliable for large quakes. Mixing types is a
known limitation, but it is standard in catalogue-level summaries.

### B. Data cleaning

**Q8. What cleaning steps did you perform?**
Duplicate check, column selection, datetime conversion, missing-value handling, removing non-earthquake
events, validating coordinates, magnitude and depth, removing cross-network duplicates, standardising text,
and feature engineering. Each step is logged with rows before and after.

**Q9. Were there missing values? How did you handle them?**
The core fields (time, location, depth, magnitude) had none. Auxiliary columns such as `horizontalError`
(54% missing) were not needed, so we dropped them. Our rule was to drop rows missing coordinates or
magnitude rather than impute them, because imputing a magnitude would create fake data. Missing text is
filled with "Unknown".

**Q10. You found 0 duplicates. Does that mean there were no duplicate events?**
No. There were no *identical rows*, but 10 events were the same earthquake reported by two networks with
different IDs. We detected them as records less than 2 seconds and 0.2° apart, and kept the USGS (`us`)
solution.

**Q11. Why didn't you delete the negative depths?**
USGS measures depth from a reference level (sea level/geoid). A small negative value means the event
started slightly above that level, for example under a mountain or volcano. The events are real, so we set
the depth to 0 km instead of deleting them.

**Q12. Why remove explosions and volcanic eruptions?**
They are not tectonic earthquakes. Nuclear tests and quarry blasts are human-made, so including them would
distort the analysis of natural seismicity.

**Q13. How did you get the country/region?**
We parsed the USGS `place` text. We took the part after the last comma, removed direction words
("south of the …"), and merged aliases ("CA", "California" → United States). A lookup table maps each
region to a continent or ocean zone, keywords catch ocean ridges and seas, and the last 10 events use
coordinate boxes.

**Q14. What are your magnitude and depth categories based on?**
Magnitude follows the standard descriptive scale: Light < 5, Moderate 5–5.9, Strong 6–6.9, Major 7–7.9,
Great 8+. Depth follows USGS: shallow 0–70 km, intermediate 70–300 km, deep 300–700 km.

### C. Trend analysis

**Q15. Which year had the most earthquakes and why?**
2011 with 9,584 events, because of the M9.1 Tōhoku earthquake in Japan and its thousands of aftershocks.
March 2011 alone had 2,401 events.

**Q16. Is earthquake activity increasing?**
The number of recorded M4.5+ events rises (Spearman ρ = 0.58, p = 0.002). But mean magnitude falls and the
number of M6+ events does not rise. This suggests better detection of smaller events, not more
earthquakes. So we cannot conclude that the Earth is becoming more active.

**Q17. How did you identify high-activity periods?**
With z-scores of yearly counts: z = (count − mean) / standard deviation. Years with z > 1 (2011, 2021,
2025, 2014) count as high activity. For months, we ranked month totals and named the largest event in
each month.

**Q18. Is there an earthquake season?**
No. After normalising for month length, rates range from 17.4 to 21 events per day, and the high months are
explained by specific aftershock sequences. Seasons are also reversed between the hemispheres, so a
seasonal analysis would not be meaningful.

**Q19. Why line and area charts for trends?**
Line charts show change over continuous time clearly. Area charts emphasise volume and show composition
when stacked. Bar charts suit comparing discrete categories such as months or weekdays.

### D. Distribution analysis

**Q20. What is the most common magnitude range?**
M4.5–4.9, with 74.4% of events. Only 2.13% are M6 or stronger.

**Q21. Why is the histogram on a log scale?**
The counts range from about 40,000 down to 1. On a linear axis the large-magnitude bars would be
invisible. On a log scale every gridline is 10×, and the straight-line decline becomes visible.

**Q22. What percentage of earthquakes are shallow?**
79.1% are shallow (< 70 km), 16.3% intermediate and 4.6% deep.

**Q23. Why are mean and median depth so different?**
The depth distribution is right-skewed: most quakes are shallow, but some are 500–700 km deep and pull the
mean up to 64 km. The median (30 km) is a better "typical" value.

**Q24. Explain a box plot.**
The box spans Q1 to Q3 (the middle 50%), the line inside is the median, and the whiskers reach to the
furthest points within 1.5 × IQR. Points beyond that are outliers; in our plot a diamond marks the maximum.

**Q25. How did you find hotspots?**
We divided the globe into 2° × 2° grid cells and counted events in each. The densest cells are the
hotspots; the top one is near Papua New Guinea with 2,182 events. It is simple and transparent. Clustering
methods such as DBSCAN are a possible extension.

**Q26. Which regions are most active and why?**
Indonesia, Japan and Papua New Guinea (27% together). They lie on subduction zones of the Pacific Ring of
Fire, where oceanic plates sink beneath other plates.

### E. Correlation analysis

**Q27. Difference between Pearson and Spearman?**
Pearson measures *linear* relationships using the actual values, and it is sensitive to outliers and skew.
Spearman correlates the *ranks*, so it captures any monotonic (consistently increasing or decreasing)
relationship and is robust to skew. We use both because depth is highly skewed.

**Q28. Is there a relationship between magnitude and depth?**
Practically none: Pearson r = −0.035, Spearman ρ = −0.074, and depth explains only 0.12% of magnitude
variation.

**Q29. But your p-value is < 0.001, so isn't it significant?**
Yes, statistically, but only because n is about 180,000. With huge samples even tiny effects get tiny
p-values. A p-value tells us the effect is probably not exactly zero; the coefficient tells us how big it
is. Here it is negligible.

**Q30. What is the Gutenberg–Richter law? What did you find?**
log₁₀N = a − bM: the number of earthquakes of at least magnitude M falls exponentially with M. We found
b ≈ 1.08 (least squares) and 1.15 (maximum likelihood) with R² = 0.998, so there are about 12× fewer
events per +1 magnitude. The global value is about 1, which validates our cleaned data.

**Q31. How did you study magnitude vs frequency?**
We aggregated frequency as N(≥M), the cumulative count, for each 0.1 magnitude step, and took log₁₀. That
gives a near-perfect negative linear relationship (r = −0.999).

**Q32. Does depth depend on location?**
Yes. A Kruskal–Wallis test across 9 zones gives H = 25,286, p < 0.001, with effect size ε² = 0.14.
Subduction zones such as Fiji–Tonga (median 532 km) have deep quakes, while mid-ocean ridges are about
10 km deep.

**Q33. Why Kruskal–Wallis and not ANOVA?**
ANOVA assumes roughly normal data with similar variances. Depth is strongly skewed and bimodal, so we used
the non-parametric, rank-based Kruskal–Wallis test.

**Q34. What does the chi-square test / Cramér's V show?**
It tests whether magnitude class and depth class are independent. χ² is significant (again because of the
large n), but Cramér's V = 0.047, which is negligible. This agrees with the correlation result.

**Q35. Does correlation prove causation?**
No. Correlation shows only that two variables move together. A third factor (for example tectonic
setting) could drive both, or the link could be coincidence.

### F. Dashboard & Gestalt

**Q36. Which tools did you use and why?**
Python with pandas and NumPy (data handling), SciPy (statistical tests), Matplotlib and Seaborn (static
report charts), Plotly (interactive charts and maps) and Streamlit (a web dashboard written in pure Python).
All are free and need no GPU.

**Q37. Are your filters real? How do they work?**
Yes. Every filter becomes a boolean condition on the dataframe (year range AND date range AND magnitude
AND depth AND zone AND region). The KPIs, charts, statistics and findings are all recomputed from the
filtered data, and results are cached so they are fast.

**Q38. Are the insights hard-coded?**
No. `generate_insights()` in `analysis.py` builds each sentence from computations on the current data. If
you filter to Europe only, the sentences change.

**Q39. How did you avoid an overcrowded map?**
The marker view draws only the strongest N events (default 4,000, adjustable). The hotspot-grid view
aggregates everything into cells. The density view shows concentration rather than individual points.
The statistics still use all events.

**Q40. Explain the Gestalt principles you used.**
- Proximity: related items placed close together, such as the KPI row and paired charts.
- Similarity: the same colour always means the same thing (blue counts, orange magnitude, violet depth).
- Continuity: a logical A→F flow, and aligned time axes.
- Closure: bordered panels group each chart with its explanation.
- Figure–ground: dark background with bright data, so the data stands out.
- Common region: all filters in the sidebar.

**Q41. Why a dark theme?**
It gives strong figure–ground contrast, so the bright earthquake markers stand out on the map. We checked
that every data colour has at least 3:1 contrast against the panels.

### G. General

**Q42. What are the limitations?**
M4.5+ only; improving detection over time; aftershocks are not independent; region names parsed from text;
mixed magnitude types; no prediction.

**Q43. Can this system predict earthquakes?**
No. It describes past patterns. No current scientific method can predict the exact time, place and
magnitude of a future earthquake.

**Q44. What would you add in future?**
Aftershock declustering, a plate-boundary overlay, DBSCAN clustering, live updates from USGS feeds, and
region-wise b-value maps.

**Q45. What was the most challenging part?**
Data quality issues that are not obvious at first glance. Examples: the same earthquake recorded by two
networks with different IDs, garbled accented place names (we fixed this by decoding the download as
UTF-8), and turning free-text place descriptions into consistent regions.

---

## Part 3 – Individual contribution (fill in per team member)

| Member | Main responsibility | Be ready to explain |
|---|---|---|
| _Name 1_ | Data collection & cleaning | Q2–Q14, `data_collection.py`, `data_cleaning.py` |
| _Name 2_ | Trend & distribution analysis | Q15–Q26, notebook Phases 4–5 |
| _Name 3_ | Correlation & statistics | Q27–Q35, `analysis.py` |
| _Name 4_ | Dashboard & design | Q36–Q41, `app.py`, `visualizations.py` |
