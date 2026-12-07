"""Build a small warehouse once per test session and share it across tests."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from retail_pipeline.config import GenerationConfig
from retail_pipeline.generate import write_raw_extract
from retail_pipeline.pipeline import run_pipeline

TEST_CONFIG = GenerationConfig(n_customers=400, n_products=40, n_orders=3_000, seed=7)


@pytest.fixture(scope="session")
def raw_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Directory holding a freshly generated raw extract."""
    directory = tmp_path_factory.mktemp("raw")
    write_raw_extract(TEST_CONFIG, output_dir=directory)
    return directory


@pytest.fixture(scope="session")
def con(raw_dir: Path, tmp_path_factory: pytest.TempPathFactory) -> Iterator[duckdb.DuckDBPyConnection]:
    """Read-only connection to a warehouse built from ``raw_dir``."""
    db_path = tmp_path_factory.mktemp("warehouse") / "test.duckdb"
    run_pipeline(db_path=db_path, raw_dir=raw_dir)
    connection = duckdb.connect(str(db_path), read_only=True)
    yield connection
    connection.close()


@pytest.fixture(scope="session")
def raw_orders(raw_dir: Path) -> pd.DataFrame:
    """The source order lines, read straight from CSV (independent of the pipeline)."""
    return pd.read_csv(raw_dir / "orders.csv")


def scalar(con: duckdb.DuckDBPyConnection, sql: str) -> object:
    """Run a query that returns a single value."""
    return con.execute(sql).fetchone()[0]
