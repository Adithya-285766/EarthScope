"""
Phase 1 - Data Collection
=========================
Downloads REAL earthquake records from the USGS Earthquake Catalog
(FDSN Event Web Service) and saves them as data/raw_earthquake_data.csv.

Source  : https://earthquake.usgs.gov/fdsnws/event/1/
Scope   : Global, magnitude >= 4.5, 2000-01-01 to 2025-12-31

Why M4.5+?  USGS states that its catalog is reasonably complete worldwide for
events of magnitude 4.5 and above. Smaller quakes are recorded far more often
in places with dense sensor networks (e.g. California), which would bias any
global comparison. Using M4.5+ keeps the comparison fair across regions.

The API returns at most 20,000 events per request, so we download one year
at a time (roughly 6,000-9,000 events per year) and join the pieces.

Run:  python src/data_collection.py
"""

import io
import sys
import time
from pathlib import Path

import pandas as pd
import requests

# On many Windows machines Python cannot find the system's root certificates,
# which gives "CERTIFICATE_VERIFY_FAILED". truststore makes Python use the
# operating-system certificate store (verification stays ON - it is not disabled).
try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

API_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
START_YEAR = 2000
END_YEAR = 2025
MIN_MAGNITUDE = 4.5

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data" / "raw_earthquake_data.csv"


def fetch_period(start: str, end: str, retries: int = 3) -> pd.DataFrame:
    """Download all events between two dates (CSV format) from USGS."""
    params = {
        "format": "csv",
        "starttime": start,
        "endtime": end,
        "minmagnitude": MIN_MAGNITUDE,
        "orderby": "time-asc",
        "limit": 20000,
    }
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(API_URL, params=params, timeout=120)
            resp.raise_for_status()
            # Decode bytes explicitly as UTF-8 (USGS does not always send a charset,
            # and requests would otherwise guess Latin-1 and garble names like "Néa Anatolí").
            return pd.read_csv(io.BytesIO(resp.content), encoding="utf-8")
        except (requests.RequestException, pd.errors.ParserError) as err:
            print(f"   attempt {attempt} failed: {err}")
            time.sleep(5 * attempt)
    raise RuntimeError(f"Could not download data for {start} .. {end}")


def collect() -> pd.DataFrame:
    frames = []
    for year in range(START_YEAR, END_YEAR + 1):
        # Two half-year requests per year keep each response well below the 20k cap.
        for start, end in ((f"{year}-01-01", f"{year}-07-01"),
                           (f"{year}-07-01", f"{year + 1}-01-01")):
            df = fetch_period(start, end)
            if len(df) >= 20000:
                raise RuntimeError(f"Hit the 20k API cap for {start}; split further.")
            frames.append(df)
            print(f"  {start} -> {end}: {len(df):>5} events")
            time.sleep(0.5)  # be polite to the public API
    raw = pd.concat(frames, ignore_index=True)
    return raw


def main() -> None:
    print(f"Downloading USGS earthquakes M{MIN_MAGNITUDE}+ "
          f"for {START_YEAR}-{END_YEAR} (global)...")
    raw = collect()
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw.to_csv(RAW_PATH, index=False)
    print(f"\nSaved {len(raw):,} rows x {raw.shape[1]} columns -> {RAW_PATH}")
    print("Columns:", ", ".join(raw.columns))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}")
        sys.exit(1)
