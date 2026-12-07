"""Download Australian public holidays from the Nager.Date public API.

The result is saved as a CSV snapshot in ``data/reference`` and committed to the
repository, so the pipeline and CI never depend on the network. Re-run this
module only when you want to refresh the snapshot.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

from retail_pipeline.config import REFERENCE_DIR

NAGER_URL = "https://date.nager.at/api/v3/PublicHolidays/{year}/AU"


def fetch_holidays(year: int, timeout: int = 30) -> list[dict]:
    """Return the raw holiday records for one year."""
    response = requests.get(NAGER_URL.format(year=year), timeout=timeout)
    response.raise_for_status()
    return response.json()


def to_frame(records: list[dict]) -> pd.DataFrame:
    """Flatten Nager.Date records into one row per holiday."""
    rows = [
        {
            "holiday_date": record["date"],
            "holiday_name": record["name"],
            "is_national": bool(record["global"]),
            # Nager returns state codes like "AU-SA"; keep "SA" for readability.
            "states": ";".join(code.removeprefix("AU-") for code in record["counties"] or []),
        }
        for record in records
    ]
    return pd.DataFrame(rows).drop_duplicates()


def save_public_holidays(years: range, output_dir: Path = REFERENCE_DIR) -> Path:
    """Download holidays for ``years`` and write them to ``au_public_holidays.csv``."""
    frames = [to_frame(fetch_holidays(year)) for year in years]
    holidays = pd.concat(frames, ignore_index=True).sort_values("holiday_date")
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "au_public_holidays.csv"
    holidays.to_csv(path, index=False)
    return path
