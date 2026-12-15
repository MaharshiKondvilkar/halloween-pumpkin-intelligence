"""Transformation of USDA long-form rows into an analytical dataset."""

from __future__ import annotations

import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable


MEASURE_ACRES = "PUMPKINS - ACRES HARVESTED"
MEASURE_PRODUCTION = "PUMPKINS - PRODUCTION, MEASURED IN CWT"
MEASURE_YIELD = "PUMPKINS - YIELD, MEASURED IN CWT / ACRE"
EXPECTED_MEASURES = (MEASURE_ACRES, MEASURE_PRODUCTION, MEASURE_YIELD)


class TransformError(ValueError):
    """Raised when source rows cannot be transformed safely."""


def parse_numeric(value: str) -> tuple[Decimal | None, str]:
    """Parse a USDA value while retaining suppressed and missing semantics."""
    text = value.strip()
    if text == "(D)":
        return None, "suppressed"
    if text == "":
        return None, "missing"

    normalized = text.replace(",", "")
    try:
        number = Decimal(normalized)
    except InvalidOperation as exc:
        raise TransformError(f"Invalid numeric data {value!r}") from exc
    if not number.is_finite():
        raise TransformError(f"Invalid numeric data {value!r}: value is not finite")
    return number, "reported"


def decimal_csv_text(number: Decimal | None) -> str:
    if number is None:
        return ""
    return format(number, "f")


def transform_rows(rows: list[dict[str, str]]) -> list[dict[str, str | int]]:
    """Pivot source rows to one record per year and geographic label."""
    pivot: dict[tuple[int, str], dict[str, str | int]] = {}
    seen_keys: set[tuple[int, str]] = set()

    for source_row_number, row in enumerate(rows, start=2):
        year_text = row["Year"].strip()
        try:
            year = int(year_text)
        except ValueError as exc:
            raise TransformError(
                f"Invalid year {year_text!r} at source row {source_row_number}"
            ) from exc
        if year < 1900 or year > 2100:
            raise TransformError(
                f"Invalid year {year_text!r} at source row {source_row_number}"
            )

        measure = row["Data Item"].strip()
        if measure not in EXPECTED_MEASURES:
            raise TransformError(
                f"Unexpected measure {measure!r} at source row {source_row_number}"
            )

        geographic_label = row["State"].strip()
        if not geographic_label:
            raise TransformError(
                f"Missing geographic label at source row {source_row_number}"
            )
        key = (year, geographic_label)
        if key not in pivot:
            ansi = row["State ANSI"].strip()
            geographic_identifier = ansi if ansi else "OTHER_STATES"
            pivot[key] = {
                "year": year,
                "geographic_identifier": geographic_identifier,
                "geographic_label": geographic_label,
                "harvested_acres": "",
                "harvested_acres_status": "",
                "production_cwt": "",
                "production_cwt_status": "",
                "yield_cwt_per_acre": "",
                "yield_cwt_per_acre_status": "",
                "source_row_numbers": [],
                "source_record_count": 0,
            }

        record = pivot[key]
        existing_identifier = record["geographic_identifier"]
        current_identifier = row["State ANSI"].strip() or "OTHER_STATES"
        if existing_identifier != current_identifier:
            raise TransformError(
                f"Geographic identifier conflict for key ({year}, {geographic_label})"
            )

        number, status = parse_numeric(row["Value"])
        if measure == MEASURE_ACRES:
            value_field, status_field = "harvested_acres", "harvested_acres_status"
        elif measure == MEASURE_PRODUCTION:
            value_field, status_field = "production_cwt", "production_cwt_status"
        else:
            value_field, status_field = "yield_cwt_per_acre", "yield_cwt_per_acre_status"

        if record[status_field]:
            raise TransformError(
                f"Duplicate business key and measure: ({year}, {geographic_label}, {measure})"
            )
        record[value_field] = decimal_csv_text(number)
        record[status_field] = status
        source_rows = record["source_row_numbers"]
        assert isinstance(source_rows, list)
        source_rows.append(source_row_number)
        record["source_record_count"] = int(record["source_record_count"]) + 1

    records: list[dict[str, str | int]] = []
    for key in sorted(pivot, key=lambda item: (item[0], item[1])):
        record = pivot[key]
        source_rows = record["source_row_numbers"]
        assert isinstance(source_rows, list)
        record["source_row_numbers"] = "|".join(
            str(number) for number in sorted(source_rows)
        )
        records.append(record)
    return records


def write_analytical_csv(
    path: str | Path, records: list[dict[str, str | int]]
) -> None:
    """Write the analytical dataset deterministically."""
    fieldnames = [
        "year",
        "geographic_identifier",
        "geographic_label",
        "harvested_acres",
        "harvested_acres_status",
        "production_cwt",
        "production_cwt_status",
        "yield_cwt_per_acre",
        "yield_cwt_per_acre_status",
        "source_row_numbers",
        "source_record_count",
    ]
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
