"""CSV ingestion for the raw USDA pumpkin dataset."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable


REQUIRED_SOURCE_COLUMNS = (
    "Year",
    "Geo Level",
    "State",
    "State ANSI",
    "Commodity",
    "Data Item",
    "Value",
)


class IngestError(ValueError):
    """Raised when the source CSV cannot be ingested safely."""


def read_usda_csv(path: str | Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read a USDA CSV as strings and validate its header."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise IngestError(f"Raw CSV not found: {csv_path}")

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise IngestError(f"CSV has no header: {csv_path}")

            fieldnames = list(reader.fieldnames)
            missing = [name for name in REQUIRED_SOURCE_COLUMNS if name not in fieldnames]
            if missing:
                raise IngestError(
                    f"Invalid source schema in {csv_path}; missing required columns: "
                    + ", ".join(missing)
                )

            rows: list[dict[str, str]] = []
            for line_number, row in enumerate(reader, start=2):
                if None in row:
                    raise IngestError(
                        f"Malformed CSV at line {line_number}: unexpected extra fields"
                    )
                if any(value is None for value in row.values()):
                    raise IngestError(
                        f"Malformed CSV at line {line_number}: missing one or more fields"
                    )
                rows.append({key: value for key, value in row.items()})
    except UnicodeDecodeError as exc:
        raise IngestError(f"CSV encoding is not valid UTF-8: {csv_path}") from exc
    except csv.Error as exc:
        raise IngestError(f"Malformed CSV in {csv_path}: {exc}") from exc

    if not rows:
        raise IngestError(f"CSV contains no data rows: {csv_path}")
    return fieldnames, rows
