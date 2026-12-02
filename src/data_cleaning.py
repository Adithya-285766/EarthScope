"""
Phase 2 - Data Understanding and Preprocessing
==============================================
Input : data/raw_earthquake_data.csv      (from src/data_collection.py)
Output: data/cleaned_earthquake_data.csv
        report/data_quality_report.md     (human-readable quality report)
        report/data_quality_summary.json  (same numbers, machine-readable)

Every cleaning step is logged (rows before -> rows after, and why), so the full
preprocessing story can be shown during evaluation.

Run:  python src/data_cleaning.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regions import assign_regions  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data" / "raw_earthquake_data.csv"
CLEAN_PATH = PROJECT_ROOT / "data" / "cleaned_earthquake_data.csv"
REPORT_DIR = PROJECT_ROOT / "report"

# Columns the analysis actually uses
CORE_COLUMNS = ["id", "time", "latitude", "longitude", "depth", "mag", "magType",
                "place", "type", "status", "net"]

MIN_MAG = 4.5            # scope of the downloaded catalogue
MAX_VALID_DEPTH = 800    # km - deepest recorded quakes are ~700-750 km

# ---- Category definitions (clearly stated thresholds) -------------------- #
# Magnitude classes follow the standard USGS / Michigan Tech descriptive scale.
MAG_BINS = [4.5, 5.0, 6.0, 7.0, 8.0, 10.0]
MAG_LABELS = ["Light (4.5-4.9)", "Moderate (5.0-5.9)", "Strong (6.0-6.9)",
              "Major (7.0-7.9)", "Great (8.0+)"]
# Depth classes follow the standard USGS definition.
DEPTH_BINS = [-0.001, 70, 300, MAX_VALID_DEPTH]
DEPTH_LABELS = ["Shallow (0-70 km)", "Intermediate (70-300 km)", "Deep (300-700 km)"]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class CleaningLog:
    """Records each step: how many rows went in, how many came out, and why."""

    def __init__(self) -> None:
        self.steps: list[dict] = []

    def add(self, step: str, before: int, after: int, detail: str) -> None:
        self.steps.append({"step": step, "rows_before": before, "rows_after": after,
                           "rows_removed": before - after, "detail": detail})
        print(f"  [{step}] {before:,} -> {after:,} (removed {before - after:,}) | {detail}")


def load_raw(path: Path = RAW_PATH) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run `python src/data_collection.py` first.")
    return pd.read_csv(path, encoding="utf-8")


def remove_near_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """
    The same physical earthquake is sometimes reported by two networks under
    different IDs (e.g. 'us' and 'ak'). We treat two records as the same event if
    they are < 2 seconds apart AND within 0.2 degrees in latitude and longitude.
    When that happens we keep the USGS 'us' network solution if there is one.
    """
    d = df.sort_values("time").reset_index(drop=True)
    dt = d["time"].diff().dt.total_seconds().abs()
    dlat = d["latitude"].diff().abs()
    dlon = d["longitude"].diff().abs()
    same_as_previous = (dt < 2) & (dlat < 0.2) & (dlon < 0.2)
    group = (~same_as_previous).cumsum()
    # Prefer the 'us' network record inside each group, otherwise the first one.
    d["_pref"] = (d["net"] != "us").astype(int)
    keep_idx = d.sort_values(["_pref", "time"]).groupby(group, sort=False).head(1).index
    cleaned = d.loc[sorted(keep_idx)].drop(columns="_pref").reset_index(drop=True)
    return cleaned, len(d) - len(cleaned)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create time features, categories, regions and energy."""
    out = df.copy()
    t = out["time"]
    out["date"] = t.dt.date.astype(str)
    out["year"] = t.dt.year
    out["month"] = t.dt.month
    out["month_name"] = pd.Categorical(t.dt.month.map(lambda m: MONTH_NAMES[m - 1]),
                                       categories=MONTH_NAMES, ordered=True)
    out["day"] = t.dt.day
    out["hour"] = t.dt.hour                      # UTC hour
    out["day_of_week"] = pd.Categorical(t.dt.day_name(), categories=DAY_NAMES, ordered=True)
    out["quarter"] = "Q" + t.dt.quarter.astype(str)
    out["year_month"] = t.dt.strftime("%Y-%m")

    out["mag_category"] = pd.cut(out["mag"], bins=MAG_BINS, labels=MAG_LABELS,
                                 right=False, include_lowest=True)
    out["depth_category"] = pd.cut(out["depth"], bins=DEPTH_BINS, labels=DEPTH_LABELS)

    # Seismic energy (Gutenberg-Richter energy relation): log10(E [J]) = 1.5*M + 4.8
    out["energy_joules"] = np.power(10.0, 1.5 * out["mag"] + 4.8)

    out["abs_latitude"] = out["latitude"].abs()
    out["hemisphere"] = np.where(out["latitude"] >= 0, "Northern", "Southern")
    out = assign_regions(out)
    return out


def missing_summary(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"missing_count": df.isna().sum(),
                         "missing_percent": (df.isna().mean() * 100).round(2)})


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = CleaningLog()
    report: dict = {"original_shape": list(raw.shape),
                    "original_dtypes": raw.dtypes.astype(str).to_dict(),
                    "missing_before": missing_summary(raw)["missing_count"].to_dict()}

    df = raw.copy()

    # 1. Exact duplicates and duplicate IDs
    n = len(df)
    report["exact_duplicate_rows"] = int(df.duplicated().sum())
    report["duplicate_ids"] = int(df.duplicated("id").sum())
    df = df.drop_duplicates().drop_duplicates("id")
    log.add("Remove exact duplicates / repeated IDs", n, len(df),
            f"{report['exact_duplicate_rows']} identical rows, {report['duplicate_ids']} repeated IDs")

    # 2. Keep only the columns needed for analysis
    dropped_cols = [c for c in df.columns if c not in CORE_COLUMNS]
    report["dropped_columns"] = {c: round(float(df[c].isna().mean() * 100), 2) for c in dropped_cols}
    df = df[CORE_COLUMNS].copy()
    log.add("Drop auxiliary measurement columns", len(df), len(df),
            f"dropped {len(dropped_cols)} auxiliary metadata / network-quality columns (not used; several 31-54% missing)")

    # 3. Convert timestamps to proper UTC datetimes
    n = len(df)
    df["time"] = pd.to_datetime(df["time"], utc=True, errors="coerce", format="ISO8601")
    report["unparseable_timestamps"] = int(df["time"].isna().sum())
    df = df.dropna(subset=["time"])
    log.add("Parse timestamps (ISO-8601 -> UTC datetime)", n, len(df),
            f"{report['unparseable_timestamps']} timestamps could not be parsed")

    # 4. Missing values in core fields. Coordinates / magnitude / depth cannot be
    #    imputed without inventing data, so such rows are dropped. Text fields are filled.
    n = len(df)
    core_numeric = ["latitude", "longitude", "depth", "mag"]
    report["missing_core_numeric"] = int(df[core_numeric].isna().any(axis=1).sum())
    df = df.dropna(subset=core_numeric)
    df["place"] = df["place"].fillna("Unknown location")
    df["magType"] = df["magType"].fillna("unknown")
    df["status"] = df["status"].fillna("unknown")
    log.add("Handle missing values", n, len(df),
            f"{report['missing_core_numeric']} rows missing lat/lon/depth/mag dropped; "
            "missing text fields filled with 'Unknown'")

    # 5. Non-earthquake events (explosions, mine collapses, ...)
    n = len(df)
    report["non_earthquake_events"] = df.loc[df["type"] != "earthquake", "type"].value_counts().to_dict()
    df = df[df["type"] == "earthquake"]
    log.add("Keep only tectonic 'earthquake' events", n, len(df),
            f"removed {report['non_earthquake_events']}")

    # 6. Invalid coordinates
    n = len(df)
    bad_coord = ~df["latitude"].between(-90, 90) | ~df["longitude"].between(-180, 180)
    report["invalid_coordinates"] = int(bad_coord.sum())
    df = df[~bad_coord]
    log.add("Validate latitude [-90,90] / longitude [-180,180]", n, len(df),
            f"{report['invalid_coordinates']} invalid coordinate rows")

    # 7. Invalid magnitude (outside catalogue scope or physically impossible)
    n = len(df)
    bad_mag = ~df["mag"].between(MIN_MAG, 10)
    report["out_of_range_magnitude"] = int(bad_mag.sum())
    df = df[~bad_mag]
    log.add(f"Validate magnitude [{MIN_MAG}, 10]", n, len(df),
            f"{report['out_of_range_magnitude']} rows outside range "
            "(e.g. magnitude revised below 4.5 after download query)")

    # 8. Depth: small negative depths mean the hypocentre is above the sea-level
    #    reference (USGS documents this). They are set to 0 km, not deleted.
    n = len(df)
    neg = df["depth"] < 0
    report["negative_depths_clipped_to_zero"] = int(neg.sum())
    df["depth_adjusted"] = neg
    df.loc[neg, "depth"] = 0.0
    too_deep = df["depth"] > MAX_VALID_DEPTH
    report["depth_above_800km_removed"] = int(too_deep.sum())
    df = df[~too_deep]
    log.add("Validate depth", n, len(df),
            f"{int(neg.sum())} slightly negative depths set to 0 km; "
            f"{int(too_deep.sum())} rows deeper than {MAX_VALID_DEPTH} km removed")

    # 9. Inconsistent records: the same event reported twice by different networks
    n = len(df)
    df, near_dups = remove_near_duplicates(df)
    report["cross_network_duplicates"] = near_dups
    log.add("Remove cross-network duplicate events", n, len(df),
            f"{near_dups} events reported twice (<2 s apart, <0.2 deg apart)")

    # 10. Standardise text
    df["magType"] = df["magType"].str.lower().str.strip()
    df["place"] = df["place"].str.strip()

    # 11. Feature engineering
    df = add_features(df)
    df = df.sort_values("time").reset_index(drop=True)
    log.add("Feature engineering", len(df), len(df),
            "added year, month, day, hour, day_of_week, quarter, magnitude/depth "
            "categories, region, zone, energy")

    report["cleaned_shape"] = list(df.shape)
    report["missing_after"] = missing_summary(df)["missing_count"].to_dict()
    report["steps"] = log.steps
    report["time_range"] = [str(df["time"].min()), str(df["time"].max())]
    report["zone_assignment"] = df["zone_method"].value_counts().to_dict()
    return df, report


def write_quality_report(report: dict, path: Path) -> None:
    lines = [
        "# EarthScope - Data Quality Report",
        "",
        "_Generated automatically by `src/data_cleaning.py` from the real USGS data._",
        "",
        "## Dimensions",
        "",
        "| | Rows | Columns |",
        "|---|---:|---:|",
        f"| Original (raw) | {report['original_shape'][0]:,} | {report['original_shape'][1]} |",
        f"| Cleaned | {report['cleaned_shape'][0]:,} | {report['cleaned_shape'][1]} |",
        "",
        f"Time range after cleaning: **{report['time_range'][0]}** to **{report['time_range'][1]}** (UTC)",
        "",
        "## Cleaning steps",
        "",
        "| # | Step | Rows before | Rows after | Removed | Detail |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for i, s in enumerate(report["steps"], 1):
        lines.append(f"| {i} | {s['step']} | {s['rows_before']:,} | {s['rows_after']:,} | "
                     f"{s['rows_removed']:,} | {s['detail']} |")
    lines += ["", "## Missing values BEFORE cleaning (raw file)", "",
              "| Column | Missing | % |", "|---|---:|---:|"]
    total = report["original_shape"][0]
    for col, cnt in report["missing_before"].items():
        lines.append(f"| {col} | {cnt:,} | {cnt / total * 100:.2f} |")
    lines += ["", "## Missing values AFTER cleaning", "",
              "| Column | Missing |", "|---|---:|"]
    for col, cnt in report["missing_after"].items():
        lines.append(f"| {col} | {cnt:,} |")
    lines += ["", "## Data quality checks", "",
              f"- Exact duplicate rows: **{report['exact_duplicate_rows']}**",
              f"- Repeated event IDs: **{report['duplicate_ids']}**",
              f"- Same event reported by two networks (removed): **{report['cross_network_duplicates']}**",
              f"- Unparseable timestamps: **{report['unparseable_timestamps']}**",
              f"- Rows missing lat/lon/depth/magnitude: **{report['missing_core_numeric']}**",
              f"- Non-earthquake events removed: **{report['non_earthquake_events']}**",
              f"- Invalid coordinates: **{report['invalid_coordinates']}**",
              f"- Magnitude outside [4.5, 10]: **{report['out_of_range_magnitude']}**",
              f"- Negative depths set to 0 km: **{report['negative_depths_clipped_to_zero']}**",
              f"- Depth > 800 km removed: **{report['depth_above_800km_removed']}**",
              f"- Zone assigned from place name / from coordinates: **{report['zone_assignment']}**",
              "", "## Dropped auxiliary columns (% missing in raw data)", ""]
    for col, pct in report["dropped_columns"].items():
        lines.append(f"- `{col}`: {pct}% missing")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    print("Loading raw data...")
    raw = load_raw()
    print(f"Raw shape: {raw.shape}")
    print("\nCleaning:")
    df, report = clean(raw)

    df.to_csv(CLEAN_PATH, index=False)
    REPORT_DIR.mkdir(exist_ok=True)
    write_quality_report(report, REPORT_DIR / "data_quality_report.md")
    (REPORT_DIR / "data_quality_summary.json").write_text(
        json.dumps(report, indent=2, default=str), encoding="utf-8")

    print(f"\nCleaned shape: {df.shape}")
    print(f"Saved cleaned data -> {CLEAN_PATH}")
    print(f"Saved quality report -> {REPORT_DIR / 'data_quality_report.md'}")


if __name__ == "__main__":
    main()
