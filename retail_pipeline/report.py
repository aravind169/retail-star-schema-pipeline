"""Run the sample analytical queries and render the results as Markdown tables."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from retail_pipeline.config import DEFAULT_DB_PATH, SQL_DIR

ANALYSIS_DIR = SQL_DIR / "analysis"


def to_markdown(frame: pd.DataFrame) -> str:
    """Render a DataFrame as a GitHub-flavoured Markdown table."""
    header = "| " + " | ".join(frame.columns) + " |"
    divider = "| " + " | ".join("---" for _ in frame.columns) + " |"
    body = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join([header, divider, *body])


def run_analysis(db_path: Path = DEFAULT_DB_PATH) -> dict[str, pd.DataFrame]:
    """Execute every query in ``sql/analysis`` and return results keyed by file stem."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        return {
            path.stem: con.execute(path.read_text(encoding="utf-8")).df()
            for path in sorted(ANALYSIS_DIR.glob("*.sql"))
        }
