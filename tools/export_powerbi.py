"""
Export the cleaned earthquake data as a Power BI-ready star schema.

Run from the project root:   python tools/export_powerbi.py

Input : data/cleaned_earthquake_data.csv   (from src/data_cleaning.py)
Output: data/powerbi/
    earthquakes.csv          fact table, one row per event
    dim_date.csv             calendar table (mark it as a date table in Power BI)
    dim_magnitude.csv        magnitude categories + sort order
    dim_depth.csv            depth categories + sort order
    dim_region.csv           region -> zone lookup
    POWERBI_SETUP.md         relationships and suggested DAX measures
"""

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analysis import DAY_NAMES, DEPTH_LABELS, MAG_LABELS, MONTH_NAMES, load_clean  # noqa: E402

OUT = PROJECT_ROOT / "data" / "powerbi"

FACT_COLS = [
    "id", "datetime_utc", "date", "latitude", "longitude", "depth", "mag", "magType",
    "place", "region", "zone", "zone_method", "hemisphere", "mag_category",
    "depth_category", "energy_joules", "status", "net", "depth_adjusted",
]

SETUP_MD = """# Power BI setup for EarthScope

## 1. Load the data
Power BI Desktop: **Get data > Text/CSV**, then load every CSV in this folder.
All files are UTF-8. Dates are written as `YYYY-MM-DD` and datetimes as
`YYYY-MM-DD HH:MM:SS` (UTC) so Power BI detects their types automatically.

## 2. Relationships (Model view)
| From (many)                     | To (one)                    |
|---------------------------------|-----------------------------|
| earthquakes[date]               | dim_date[date]              |
| earthquakes[mag_category]       | dim_magnitude[mag_category] |
| earthquakes[depth_category]     | dim_depth[depth_category]   |
| earthquakes[region]             | dim_region[region]          |

Then select **dim_date > Mark as date table** using the `date` column.

## 3. Sort orders (Data view)
So categories don't sort alphabetically, use **Column tools > Sort by column**:
- dim_date[month_name]  -> sort by dim_date[month]
- dim_date[day_of_week] -> sort by dim_date[day_of_week_num]
- dim_magnitude[mag_category]   -> sort by dim_magnitude[sort_order]
- dim_depth[depth_category]     -> sort by dim_depth[sort_order]

## 4. Suggested DAX measures (on the earthquakes table)
```DAX
Total Events      = COUNTROWS ( earthquakes )
Avg Magnitude     = AVERAGE ( earthquakes[mag] )
Max Magnitude     = MAX ( earthquakes[mag] )
Avg Depth (km)    = AVERAGE ( earthquakes[depth] )
Total Energy (J)  = SUM ( earthquakes[energy_joules] )
Strong+ Events    = CALCULATE ( [Total Events], earthquakes[mag] >= 6 )
Strong+ Share     = DIVIDE ( [Strong+ Events], [Total Events] )
Events YoY %      =
    VAR prev = CALCULATE ( [Total Events], SAMEPERIODLASTYEAR ( dim_date[date] ) )
    RETURN DIVIDE ( [Total Events] - prev, prev )
```

## 5. Visual ideas (mirroring the Streamlit dashboard)
- **Map / Azure map**: latitude + longitude, size = mag, colour = depth_category
- **Line chart**: dim_date[year] vs [Total Events]
- **Column chart**: dim_magnitude[mag_category] vs [Total Events]
- **Bar chart**: top 15 earthquakes[region] by [Total Events]
- **Matrix**: dim_date[month_name] x dim_date[day_of_week] heatmap of [Total Events]
- **Scatter**: depth vs mag
- **Slicers**: year range, zone, mag_category, depth_category
- **Cards**: Total Events, Avg Magnitude, Max Magnitude, Strong+ Share
"""


def build_fact(df: pd.DataFrame) -> pd.DataFrame:
    fact = df.copy()
    # Drop the timezone suffix: Power BI parses "YYYY-MM-DD HH:MM:SS" as a datetime.
    fact["datetime_utc"] = fact["time"].dt.tz_convert("UTC").dt.strftime("%Y-%m-%d %H:%M:%S")
    fact["date"] = pd.to_datetime(fact["date"]).dt.strftime("%Y-%m-%d")
    for col in ("mag_category", "depth_category"):
        fact[col] = fact[col].astype(str)
    return fact[FACT_COLS]


def build_dim_date(df: pd.DataFrame) -> pd.DataFrame:
    dates = pd.to_datetime(df["date"])
    cal = pd.DataFrame({"date": pd.date_range(f"{dates.min().year}-01-01",
                                              f"{dates.max().year}-12-31", freq="D")})
    d = cal["date"].dt
    cal["year"] = d.year
    cal["quarter"] = "Q" + d.quarter.astype(str)
    cal["month"] = d.month
    cal["month_name"] = cal["month"].map(lambda m: MONTH_NAMES[m - 1])
    cal["year_month"] = d.strftime("%Y-%m")
    cal["day"] = d.day
    cal["day_of_week_num"] = d.day_of_week + 1  # Monday = 1
    cal["day_of_week"] = cal["day_of_week_num"].map(lambda n: DAY_NAMES[n - 1])
    cal["date"] = d.strftime("%Y-%m-%d")
    return cal


def build_dim_region(df: pd.DataFrame) -> pd.DataFrame:
    # A region can occasionally fall in more than one zone; keep its most common zone.
    return (df.groupby("region")["zone"]
              .agg(lambda s: s.value_counts().index[0])
              .reset_index()
              .sort_values("region"))


def main() -> None:
    df = load_clean()
    OUT.mkdir(parents=True, exist_ok=True)

    tables = {
        "earthquakes.csv": build_fact(df),
        "dim_date.csv": build_dim_date(df),
        "dim_magnitude.csv": pd.DataFrame({"mag_category": MAG_LABELS,
                                           "sort_order": range(1, len(MAG_LABELS) + 1)}),
        "dim_depth.csv": pd.DataFrame({"depth_category": DEPTH_LABELS,
                                       "sort_order": range(1, len(DEPTH_LABELS) + 1)}),
        "dim_region.csv": build_dim_region(df),
    }
    for name, table in tables.items():
        table.to_csv(OUT / name, index=False, encoding="utf-8")
        print(f"  {name:<20} {len(table):>8,} rows")

    (OUT / "POWERBI_SETUP.md").write_text(SETUP_MD, encoding="utf-8")
    print(f"\nWrote Power BI files to {OUT}")


if __name__ == "__main__":
    main()
