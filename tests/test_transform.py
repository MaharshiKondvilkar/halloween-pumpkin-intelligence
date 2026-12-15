from decimal import Decimal

import pytest

from pumpkin_intelligence.transform import (
    MEASURE_ACRES,
    MEASURE_PRODUCTION,
    MEASURE_YIELD,
    TransformError,
    decimal_csv_text,
    parse_numeric,
    transform_rows,
)


def source_row(
    year: str = "2025",
    state: str = "ILLINOIS",
    ansi: str = "17",
    measure: str = MEASURE_ACRES,
    value: str = "1,250",
) -> dict[str, str]:
    return {
        "Year": year,
        "Geo Level": "STATE",
        "State": state,
        "State ANSI": ansi,
        "Commodity": "PUMPKINS",
        "Data Item": measure,
        "Value": value,
    }


def test_comma_formatted_and_decimal_values_preserve_precision() -> None:
    number, status = parse_numeric("1,234.50")
    assert number == Decimal("1234.50")
    assert decimal_csv_text(number) == "1234.50"
    assert status == "reported"


def test_suppressed_and_missing_values_are_distinct() -> None:
    suppressed, suppressed_status = parse_numeric("(D)")
    missing, missing_status = parse_numeric("")
    assert suppressed is None
    assert suppressed_status == "suppressed"
    assert missing is None
    assert missing_status == "missing"


def test_invalid_numeric_value_does_not_silently_discard() -> None:
    with pytest.raises(TransformError, match="Invalid numeric data"):
        parse_numeric("not-a-number")


def test_transform_preserves_other_states_and_statuses() -> None:
    rows = [
        source_row(
            state="OTHER STATES",
            ansi="",
            measure=MEASURE_ACRES,
            value=" (D)",
        ),
        source_row(
            state="OTHER STATES",
            ansi="",
            measure=MEASURE_PRODUCTION,
            value="",
        ),
        source_row(
            state="OTHER STATES",
            ansi="",
            measure=MEASURE_YIELD,
            value="2.75",
        ),
    ]
    result = transform_rows(rows)
    assert len(result) == 1
    assert result[0]["geographic_identifier"] == "OTHER_STATES"
    assert result[0]["geographic_label"] == "OTHER STATES"
    assert result[0]["harvested_acres_status"] == "suppressed"
    assert result[0]["production_cwt_status"] == "missing"
    assert result[0]["yield_cwt_per_acre"] == "2.75"


def test_output_sorting_is_deterministic() -> None:
    rows = [
        source_row(year="2025", state="OHIO", ansi="39", measure=MEASURE_ACRES),
        source_row(year="2024", state="ILLINOIS", ansi="17", measure=MEASURE_ACRES),
    ]
    first = transform_rows(rows)
    second = transform_rows(list(reversed(rows)))
    first_keys = [
        (r["year"], r["geographic_identifier"], r["geographic_label"], r["harvested_acres"])
        for r in first
    ]
    second_keys = [
        (r["year"], r["geographic_identifier"], r["geographic_label"], r["harvested_acres"])
        for r in second
    ]
    assert first_keys == second_keys
    assert [(r["year"], r["geographic_label"]) for r in first] == [
        (2024, "ILLINOIS"),
        (2025, "OHIO"),
    ]
