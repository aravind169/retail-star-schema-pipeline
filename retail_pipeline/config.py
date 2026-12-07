"""Central paths and settings for the retail pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "sql"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
REFERENCE_DIR = DATA_DIR / "reference"
DEFAULT_DB_PATH = PROJECT_ROOT / "warehouse.duckdb"

# Raw files landed by the source extract, in load order.
RAW_TABLES: tuple[str, ...] = ("customers", "products", "stores", "orders")

# Reference data downloaded from public websites (committed as a snapshot).
REFERENCE_TABLES: tuple[str, ...] = ("au_public_holidays",)


@dataclass(frozen=True)
class GenerationConfig:
    """Volumes and date range for the synthetic source extract."""

    n_customers: int = 2_000
    n_products: int = 150
    n_orders: int = 25_000
    start_date: date = date(2023, 1, 1)
    end_date: date = date(2025, 12, 31)
    seed: int = 42
