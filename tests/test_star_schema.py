"""Data tests for the star schema: grain, keys, SCD2 logic and reconciliation.

Each test states a rule a BI developer would expect the warehouse to honour.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import duckdb
import pandas as pd

from tests.conftest import scalar

# --- Grain -----------------------------------------------------------------


def test_fact_sales_grain_is_one_row_per_order_line(con: duckdb.DuckDBPyConnection) -> None:
    duplicates = scalar(
        con,
        "SELECT COUNT(*) FROM (SELECT order_id, line_number FROM marts.fact_sales "
        "GROUP BY ALL HAVING COUNT(*) > 1)",
    )
    assert duplicates == 0


def test_fact_sales_grain_columns_are_never_null(con: duckdb.DuckDBPyConnection) -> None:
    nulls = scalar(con, "SELECT COUNT(*) FROM marts.fact_sales WHERE order_id IS NULL OR line_number IS NULL")
    assert nulls == 0


# --- Surrogate keys ----------------------------------------------------------


def _key_is_unique_and_not_null(con: duckdb.DuckDBPyConnection, table: str, key: str) -> bool:
    total, distinct, nulls = con.execute(
        f"SELECT COUNT(*), COUNT(DISTINCT {key}), COUNT(*) - COUNT({key}) FROM marts.{table}"
    ).fetchone()
    return total == distinct and nulls == 0


def test_dim_customer_surrogate_key_is_unique(con: duckdb.DuckDBPyConnection) -> None:
    assert _key_is_unique_and_not_null(con, "dim_customer", "customer_key")


def test_dim_product_and_dim_store_surrogate_keys_are_unique(con: duckdb.DuckDBPyConnection) -> None:
    assert _key_is_unique_and_not_null(con, "dim_product", "product_key")
    assert _key_is_unique_and_not_null(con, "dim_store", "store_key")


def test_dim_date_is_unique_and_has_no_gaps(con: duckdb.DuckDBPyConnection) -> None:
    rows, distinct_keys, span_days = con.execute(
        "SELECT COUNT(*), COUNT(DISTINCT date_key), DATEDIFF('day', MIN(full_date), MAX(full_date)) + 1 "
        "FROM marts.dim_date"
    ).fetchone()
    assert rows == distinct_keys == span_days


# --- Referential integrity (no orphan foreign keys) ----------------------------


def _orphan_count(con: duckdb.DuckDBPyConnection, fact_key: str, dim_table: str) -> int:
    return scalar(
        con,
        f"SELECT COUNT(*) FROM marts.fact_sales AS f "
        f"LEFT JOIN marts.{dim_table} AS d ON d.{fact_key} = f.{fact_key} "
        f"WHERE d.{fact_key} IS NULL",
    )


def test_every_fact_customer_key_exists_in_dim_customer(con: duckdb.DuckDBPyConnection) -> None:
    assert _orphan_count(con, "customer_key", "dim_customer") == 0


def test_every_fact_product_and_store_key_exists_in_its_dimension(con: duckdb.DuckDBPyConnection) -> None:
    assert _orphan_count(con, "product_key", "dim_product") == 0
    assert _orphan_count(con, "store_key", "dim_store") == 0


def test_every_fact_date_key_exists_in_dim_date(con: duckdb.DuckDBPyConnection) -> None:
    assert _orphan_count(con, "date_key", "dim_date") == 0


def test_no_fact_rows_fall_back_to_the_unknown_member(con: duckdb.DuckDBPyConnection) -> None:
    unknown = scalar(
        con,
        "SELECT COUNT(*) FROM marts.fact_sales WHERE -1 IN (customer_key, product_key, store_key)",
    )
    assert unknown == 0, "clean source data should resolve every lookup"


# --- SCD Type 2 ----------------------------------------------------------------


def test_scd2_each_customer_has_exactly_one_current_version(con: duckdb.DuckDBPyConnection) -> None:
    bad = scalar(
        con,
        "SELECT COUNT(*) FROM (SELECT customer_id FROM marts.dim_customer WHERE customer_key > 0 "
        "GROUP BY customer_id HAVING COUNT(*) FILTER (WHERE is_current) <> 1)",
    )
    assert bad == 0


def test_scd2_versions_are_contiguous_without_overlaps(con: duckdb.DuckDBPyConnection) -> None:
    versions = con.execute(
        "SELECT customer_id, effective_from, effective_to, "
        "LEAD(effective_from) OVER (PARTITION BY customer_id ORDER BY effective_from) AS next_from "
        "FROM marts.dim_customer WHERE customer_key > 0"
    ).df()
    assert (versions["effective_from"] <= versions["effective_to"]).all()
    closed = versions.dropna(subset=["next_from"])
    # Each closed version ends exactly one day before the next one starts.
    assert (closed["effective_to"] + pd.Timedelta(days=1) == closed["next_from"]).all()


def test_scd2_current_versions_are_open_ended(con: duckdb.DuckDBPyConnection) -> None:
    wrong = scalar(
        con,
        "SELECT COUNT(*) FROM marts.dim_customer WHERE customer_key > 0 "
        "AND is_current <> (effective_to = DATE '9999-12-31')",
    )
    assert wrong == 0


def test_fact_links_to_customer_version_valid_on_order_date(con: duckdb.DuckDBPyConnection) -> None:
    mismatched = scalar(
        con,
        "SELECT COUNT(*) FROM marts.fact_sales AS f "
        "JOIN marts.dim_customer AS c ON c.customer_key = f.customer_key "
        "JOIN marts.dim_date AS d ON d.date_key = f.date_key "
        "WHERE d.full_date NOT BETWEEN c.effective_from AND c.effective_to",
    )
    assert mismatched == 0
    # Guard against a vacuous pass: the test data must contain customer history.
    assert scalar(con, "SELECT COUNT(*) FROM marts.dim_customer WHERE NOT is_current") > 0


# --- Source-to-target reconciliation -------------------------------------------


def test_row_count_reconciles_source_to_fact(con: duckdb.DuckDBPyConnection, raw_orders: pd.DataFrame) -> None:
    assert scalar(con, "SELECT COUNT(*) FROM marts.fact_sales") == len(raw_orders)


def test_net_revenue_reconciles_source_to_fact(con: duckdb.DuckDBPyConnection, raw_orders: pd.DataFrame) -> None:
    """Recompute revenue from the raw CSV in Python and compare to the warehouse, to the cent."""
    cent = Decimal("0.01")
    expected = Decimal(0)
    for quantity, unit_price, discount_pct in raw_orders[["quantity", "unit_price", "discount_pct"]].itertuples(
        index=False
    ):
        gross = Decimal(int(quantity)) * Decimal(str(unit_price))
        discount = (gross * Decimal(str(discount_pct))).quantize(cent, rounding=ROUND_HALF_UP)
        expected += gross - discount
    assert scalar(con, "SELECT SUM(net_amount) FROM marts.fact_sales") == expected
