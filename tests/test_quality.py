import csv
from pathlib import Path

import pytest

from pumpkin_intelligence.quality import (
    QualityError,
    reconcile_rows,
    validate_source,
)
from pumpkin_intelligence.transform import (
    MEASURE_ACRES,
    MEASURE_PRODUCTION,
    MEASURE_YIELD,
)


def valid_rows() -> list[dict[str, str]]:
    rows = []
    for measure, value in (
        (MEASURE_ACRES, "1,200"),
        (MEASURE_PRODUCTION, "12,345"),
        (MEASURE_YIELD, "10.287"),
    ):
        rows.append({
            "Year": "2025",
            "Geo Level": "STATE",
            "State": "ILLINOIS",
            "State ANSI": "17",
            "Commodity": "PUMPKINS",
            "Data Item": measure,
            "Value": value,
        })
    return rows


def test_duplicate_business_keys_are_rejected() -> None:
    rows = valid_rows()
    rows.append(dict(rows[0]))
    with pytest.raises(QualityError, match="Duplicate business key"):
        validate_source(rows)


def test_invalid_schema_is_rejected() -> None:
    with pytest.raises(QualityError, match="missing required columns"):
        validate_source([{"Year": "2025"}])


def test_invalid_numeric_data_is_rejected() -> None:
    rows = valid_rows()
    rows[0]["Value"] = "abc"
    with pytest.raises(QualityError, match="invalid numeric"):
        validate_source(rows)


def test_missing_measure_is_rejected() -> None:
    rows = valid_rows()[:-1]
    with pytest.raises(QualityError, match="Missing expected measure"):
        validate_source(rows)


def test_suppressed_values_are_not_reported_as_zero() -> None:
    rows = valid_rows()
    rows[0]["Value"] = "(D)"
    facts = validate_source(rows)
    assert facts["suppressed_values"] == 1


def test_input_output_record_reconciliation(tmp_path: Path) -> None:
    path = tmp_path / "analytical.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["year", "source_record_count"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerow({"year": "2025", "source_record_count": "3"})
    assert reconcile_rows(valid_rows(), path) == 1

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["year", "source_record_count"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerow({"year": "2025", "source_record_count": "2"})
    with pytest.raises(QualityError, match="reconciliation failed"):
        reconcile_rows(valid_rows(), path)
