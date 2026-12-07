"""Command-line entry point: ``python -m retail_pipeline <command>``."""

from __future__ import annotations

import argparse

from retail_pipeline.config import DEFAULT_DB_PATH, GenerationConfig
from retail_pipeline.fetch_reference import save_public_holidays
from retail_pipeline.generate import write_raw_extract
from retail_pipeline.pipeline import run_pipeline
from retail_pipeline.report import run_analysis, to_markdown


def cmd_fetch_reference(_: argparse.Namespace) -> None:
    config = GenerationConfig()
    path = save_public_holidays(range(config.start_date.year, config.end_date.year + 1))
    print(f"Saved public holidays to {path}")


def cmd_generate(args: argparse.Namespace) -> None:
    counts = write_raw_extract(GenerationConfig(seed=args.seed))
    for table, rows in counts.items():
        print(f"raw/{table}.csv: {rows:,} rows")


def cmd_run(_: argparse.Namespace) -> None:
    counts = run_pipeline()
    for table, rows in counts.items():
        print(f"marts.{table}: {rows:,} rows")
    print(f"Warehouse written to {DEFAULT_DB_PATH.name}")


def cmd_report(_: argparse.Namespace) -> None:
    for name, frame in run_analysis().items():
        print(f"\n## {name}\n\n{to_markdown(frame)}")


def cmd_all(args: argparse.Namespace) -> None:
    cmd_generate(args)
    cmd_run(args)
    cmd_report(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="retail_pipeline", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch-reference", help="download AU public holidays (refreshes the snapshot)")
    generate = commands.add_parser("generate", help="generate synthetic raw CSVs")
    commands.add_parser("run", help="build staging and star schema in DuckDB")
    commands.add_parser("report", help="run sample analytical queries")
    everything = commands.add_parser("all", help="generate, run and report")
    for sub in (generate, everything):
        sub.add_argument("--seed", type=int, default=GenerationConfig.seed)
    return parser


HANDLERS = {
    "fetch-reference": cmd_fetch_reference,
    "generate": cmd_generate,
    "run": cmd_run,
    "report": cmd_report,
    "all": cmd_all,
}


def main() -> None:
    args = build_parser().parse_args()
    HANDLERS[args.command](args)


if __name__ == "__main__":
    main()
