"""Data quality validation for source and analytical pumpkin records."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from .ingest import REQUIRED_SOURCE_COLUMNS
from .transform import EXPECTED_MEASURES, TransformError


class QualityError(ValueError):
    """Raised when a dataset quality invariant fails."""


def validate_source(rows: list[dict[str, str]]) -> dict[str, int]:
    """Validate required source semantics and return coverage facts."""
    missing_columns = [
        name for name in REQUIRED_SOURCE_COLUMNS if name not in rows[0]
    ] if rows else list(REQUIRED_SOURCE_COLUMNS)
    if missing_columns:
        raise QualityError(
            "Invalid source schema; missing required columns: "
            + ", ".join(missing_columns)
        )

    measure_counts = Counter(row["Data Item"].strip() for row in rows)
    missing_measures = [
        measure for measure in EXPECTED_MEASURES
        if measure_counts[measure] == 0
    ]
    if missing_measures:
        raise QualityError(
            "Missing expected measure(s): " + ", ".join(missing_measures)
        )

    unexpected = sorted(set(measure_counts) - set(EXPECTED_MEASURES))
    if unexpected:
        raise QualityError(
            "Unexpected measure(s): " + ", ".join(unexpected)
        )

    business_keys: Counter[tuple[str, str, str]] = Counter()
    suppressed_count = 0
    numeric_error_count = 0
    for source_row_number, row in enumerate(rows, start=2):
        year_text = row["Year"].strip()
        try:
            year = int(year_text)
        except ValueError as exc:
            raise QualityError(
                f"Invalid year {year_text!r} at source row {source_row_number}"
            ) from exc
        if year < 1900 or year > 2100:
            raise QualityError(
                f"Invalid year {year_text!r} at source row {source_row_number}"
            )

        geographic_label = row["State"].strip()
        if not geographic_label:
            raise QualityError(
                f"Missing geographic label at source row {source_row_number}"
            )
        business_keys[(year_text, geographic_label, row["Data Item"].strip())] += 1

        value = row["Value"].strip()
        if value == "(D)":
            suppressed_count += 1
        elif value == "":
            continue
        else:
            normalized = value.replace(",", "")
            try:
                import decimal
                number = decimal.Decimal(normalized)
                if not number.is_finite():
                    raise decimal.InvalidOperation
            except decimal.InvalidOperation:
                numeric_error_count += 1

    duplicates = [
        key for key, count in business_keys.items() if count > 1
    ]
    if duplicates:
        rendered = "; ".join(
            f"(year={year}, state={state}, measure={measure})"
            for year, state, measure in duplicates[:10]
        )
        raise QualityError(f"Duplicate business key(s): {rendered}")
    if numeric_error_count:
        raise QualityError(
            f"{numeric_error_count} invalid numeric value(s) found in source data"
        )

    return {
        "source_rows": len(rows),
        "geographic_labels": len({row["State"].strip() for row in rows}),
        "suppressed_values": suppressed_count,
    }


def reconcile_rows(source_rows: list[dict[str, str]], output_path: str | Path) -> int:
    """Require each source record to be represented once in the analytical output."""
    output_path = Path(output_path)
    with output_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        output_rows = list(reader)

    represented = sum(int(row["source_record_count"]) for row in output_rows)
    if represented != len(source_rows):
        raise QualityError(
            f"Input/output row reconciliation failed: "
            f"{len(source_rows)} source rows, {represented} represented"
        )
    return len(output_rows)
