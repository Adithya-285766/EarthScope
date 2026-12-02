# EarthScope - Data Quality Report

_Generated automatically by `src/data_cleaning.py` from the real USGS data._

## Dimensions

| | Rows | Columns |
|---|---:|---:|
| Original (raw) | 181,683 | 22 |
| Cleaned | 181,590 | 29 |

Time range after cleaning: **2000-01-01 01:19:26.990000+00:00** to **2025-12-31 23:04:28.213000+00:00** (UTC)

## Cleaning steps

| # | Step | Rows before | Rows after | Removed | Detail |
|---:|---|---:|---:|---:|---|
| 1 | Remove exact duplicates / repeated IDs | 181,683 | 181,683 | 0 | 0 identical rows, 0 repeated IDs |
| 2 | Drop auxiliary measurement columns | 181,683 | 181,683 | 0 | dropped 11 auxiliary metadata / network-quality columns (not used; several 31-54% missing) |
| 3 | Parse timestamps (ISO-8601 -> UTC datetime) | 181,683 | 181,683 | 0 | 0 timestamps could not be parsed |
| 4 | Handle missing values | 181,683 | 181,683 | 0 | 0 rows missing lat/lon/depth/mag dropped; missing text fields filled with 'Unknown' |
| 5 | Keep only tectonic 'earthquake' events | 181,683 | 181,601 | 82 | removed {'volcanic eruption': 71, 'nuclear explosion': 5, 'explosion': 2, 'landslide': 2, 'rock burst': 1, 'mine collapse': 1} |
| 6 | Validate latitude [-90,90] / longitude [-180,180] | 181,601 | 181,601 | 0 | 0 invalid coordinate rows |
| 7 | Validate magnitude [4.5, 10] | 181,601 | 181,600 | 1 | 1 rows outside range (e.g. magnitude revised below 4.5 after download query) |
| 8 | Validate depth | 181,600 | 181,600 | 0 | 12 slightly negative depths set to 0 km; 0 rows deeper than 800 km removed |
| 9 | Remove cross-network duplicate events | 181,600 | 181,590 | 10 | 10 events reported twice (<2 s apart, <0.2 deg apart) |
| 10 | Feature engineering | 181,590 | 181,590 | 0 | added year, month, day, hour, day_of_week, quarter, magnitude/depth categories, region, zone, energy |

## Missing values BEFORE cleaning (raw file)

| Column | Missing | % |
|---|---:|---:|
| time | 0 | 0.00 |
| latitude | 0 | 0.00 |
| longitude | 0 | 0.00 |
| depth | 0 | 0.00 |
| mag | 0 | 0.00 |
| magType | 0 | 0.00 |
| nst | 67,373 | 37.08 |
| gap | 17,313 | 9.53 |
| dmin | 90,064 | 49.57 |
| rms | 4,877 | 2.68 |
| net | 0 | 0.00 |
| id | 0 | 0.00 |
| updated | 0 | 0.00 |
| place | 0 | 0.00 |
| type | 0 | 0.00 |
| horizontalError | 97,446 | 53.64 |
| depthError | 56,090 | 30.87 |
| magError | 91,601 | 50.42 |
| magNst | 28,716 | 15.81 |
| status | 0 | 0.00 |
| locationSource | 0 | 0.00 |
| magSource | 0 | 0.00 |

## Missing values AFTER cleaning

| Column | Missing |
|---|---:|
| id | 0 |
| time | 0 |
| latitude | 0 |
| longitude | 0 |
| depth | 0 |
| mag | 0 |
| magType | 0 |
| place | 0 |
| type | 0 |
| status | 0 |
| net | 0 |
| depth_adjusted | 0 |
| date | 0 |
| year | 0 |
| month | 0 |
| month_name | 0 |
| day | 0 |
| hour | 0 |
| day_of_week | 0 |
| quarter | 0 |
| year_month | 0 |
| mag_category | 0 |
| depth_category | 0 |
| energy_joules | 0 |
| abs_latitude | 0 |
| hemisphere | 0 |
| region | 0 |
| zone | 0 |
| zone_method | 0 |

## Data quality checks

- Exact duplicate rows: **0**
- Repeated event IDs: **0**
- Same event reported by two networks (removed): **10**
- Unparseable timestamps: **0**
- Rows missing lat/lon/depth/magnitude: **0**
- Non-earthquake events removed: **{'volcanic eruption': 71, 'nuclear explosion': 5, 'explosion': 2, 'landslide': 2, 'rock burst': 1, 'mine collapse': 1}**
- Invalid coordinates: **0**
- Magnitude outside [4.5, 10]: **1**
- Negative depths set to 0 km: **12**
- Depth > 800 km removed: **0**
- Zone assigned from place name / from coordinates: **{'place-name': 181580, 'coordinates': 10}**

## Dropped auxiliary columns (% missing in raw data)

- `nst`: 37.08% missing
- `gap`: 9.53% missing
- `dmin`: 49.57% missing
- `rms`: 2.68% missing
- `updated`: 0.0% missing
- `horizontalError`: 53.64% missing
- `depthError`: 30.87% missing
- `magError`: 50.42% missing
- `magNst`: 15.81% missing
- `locationSource`: 0.0% missing
- `magSource`: 0.0% missing
