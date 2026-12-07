"""ELT runner: land raw CSVs in DuckDB, then build staging and the star schema with SQL.

Python only orchestrates. All transformation logic lives in versioned ``.sql``
files under ``sql/``, executed in a fixed order.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from retail_pipeline.config import (
    DEFAULT_DB_PATH,
    RAW_DIR,
    RAW_TABLES,
    REFERENCE_DIR,
    REFERENCE_TABLES,
    SQL_DIR,
)

# Transformation steps in dependency order (dimensions before the fact).
SQL_STEPS: tuple[str, ...] = (
    "staging/stg_customers.sql",
    "staging/stg_products.sql",
    "staging/stg_stores.sql",
    "staging/stg_order_lines.sql",
    "staging/stg_public_holidays.sql",
    "marts/dim_date.sql",
    "marts/dim_customer.sql",
    "marts/dim_product.sql",
    "marts/dim_store.sql",
    "marts/fact_sales.sql",
)

MART_TABLES: tuple[str, ...] = ("dim_date", "dim_customer", "dim_product", "dim_store", "fact_sales")


def _sql_path_literal(path: Path) -> str:
    """Render a file path as a safely quoted SQL string literal."""
    return "'" + path.resolve().as_posix().replace("'", "''") + "'"


def land_csv(con: duckdb.DuckDBPyConnection, table: str, csv_path: Path) -> None:
    """Load a CSV into ``raw.<table>`` as text columns; typing happens in staging."""
    con.execute(
        f"CREATE OR REPLACE TABLE raw.{table} AS "
        f"SELECT * FROM read_csv({_sql_path_literal(csv_path)}, header = true, all_varchar = true)"
    )


def run_sql_file(con: duckdb.DuckDBPyConnection, relative_path: str) -> None:
    """Execute one transformation script."""
    con.execute((SQL_DIR / relative_path).read_text(encoding="utf-8"))


def run_pipeline(
    db_path: Path = DEFAULT_DB_PATH,
    raw_dir: Path = RAW_DIR,
    reference_dir: Path = REFERENCE_DIR,
) -> dict[str, int]:
    """Build the warehouse end to end and return row counts for the mart tables."""
    with duckdb.connect(str(db_path)) as con:
        for schema in ("raw", "staging", "marts"):
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        for table in RAW_TABLES:
            land_csv(con, table, raw_dir / f"{table}.csv")
        for table in REFERENCE_TABLES:
            land_csv(con, table, reference_dir / f"{table}.csv")
        for step in SQL_STEPS:
            run_sql_file(con, step)
        return {
            table: con.execute(f"SELECT COUNT(*) FROM marts.{table}").fetchone()[0]
            for table in MART_TABLES
        }
