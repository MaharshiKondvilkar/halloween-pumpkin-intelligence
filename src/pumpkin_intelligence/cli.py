"""Command-line entry point for the pumpkin data pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ingest import IngestError, read_usda_csv
from .quality import QualityError, reconcile_rows, validate_source
from .transform import TransformError, transform_rows, write_analytical_csv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build the analytical USDA pumpkin dataset."
    )
    parser.add_argument(
        "--input",
        default="data/raw/usda_pumpkin_production_raw.csv",
        help="Raw USDA CSV path",
    )
    parser.add_argument(
        "--output",
        default="data/processed/pumpkin_analytical.csv",
        help="Processed analytical CSV path",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        _, rows = read_usda_csv(args.input)
        facts = validate_source(rows)
        analytical_rows = transform_rows(rows)
        write_analytical_csv(args.output, analytical_rows)
        output_row_count = reconcile_rows(rows, args.output)
    except (IngestError, QualityError, TransformError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(
        f"Pipeline complete: {facts['source_rows']} input rows -> "
        f"{output_row_count} analytical rows; "
        f"{facts['geographic_labels']} geographic labels; "
        f"{facts['suppressed_values']} suppressed values."
    )
    print(f"Output: {Path(args.output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
