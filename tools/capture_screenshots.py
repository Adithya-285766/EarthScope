"""
Optional helper: capture dashboard screenshots for the report.

1. Start the dashboard in one terminal:   python -m streamlit run app.py --server.port 8501
2. In another terminal run:               python tools/capture_screenshots.py

Needs:  pip install playwright   and either Google Chrome installed or
        `python -m playwright install chromium`.
Screenshots are saved to report/screenshots/.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501"
OUT = Path(__file__).resolve().parents[1] / "report" / "screenshots"
PAGES = [  # (url path of the sidebar page, file name)
    ("", "00_home.png"),  # default page lives at the root URL
    ("about", "00_about_project.png"),
    ("preprocessing", "00b_data_preprocessing.png"),
    ("explorer", "01b_global_explorer.png"),
    ("temporal", "02_temporal_analysis.png"),
    ("magnitude-depth", "03_magnitude_depth.png"),
    ("geography", "04_geography.png"),
    ("correlation", "05_correlation.png"),
    ("insights", "06_insights.png"),
    ("data", "07_data_design.png"),
]


def wait_ready(page) -> None:
    page.wait_for_selector("text=Showing", timeout=180_000)
    # wait until Streamlit has finished running the script
    page.wait_for_function(
        "() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=180_000)
    page.wait_for_timeout(2500)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome")
        except Exception:  # noqa: BLE001
            browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        page.goto(URL)
        wait_ready(page)
        page.screenshot(path=str(OUT / "01_overview.png"))
        print("saved 01_overview.png")
        # Tall viewport so each whole page renders in one image
        page.set_viewport_size({"width": 1600, "height": 4200})
        for path, fname in PAGES:
            page.goto(f"{URL.rstrip('/')}/{path}")
            wait_ready(page)
            page.wait_for_timeout(5000)  # allow map tiles to load
            page.screenshot(path=str(OUT / fname), full_page=True)
            print("saved", fname)
        browser.close()


if __name__ == "__main__":
    main()
