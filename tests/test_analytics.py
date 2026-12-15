import csv
from pathlib import Path

import pytest

from pumpkin_intelligence.analytics import AnalyticsError, run_analytics


FIELDS = [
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


def analytical_row(
    year: int,
    identifier: str,
    label: str,
    acres: str,
    acres_status: str,
    production: str,
    production_status: str,
    yield_value: str,
    yield_status: str,
) -> dict[str, str | int]:
    return {
        "year": year,
        "geographic_identifier": identifier,
        "geographic_label": label,
        "harvested_acres": acres,
        "harvested_acres_status": acres_status,
        "production_cwt": production,
        "production_cwt_status": production_status,
        "yield_cwt_per_acre": yield_value,
        "yield_cwt_per_acre_status": yield_status,
        "source_row_numbers": "1|2|3",
        "source_record_count": 3,
    }


def fixture_rows() -> list[dict[str, str | int]]:
    rows = []
    for year, a_production, a_yield in (
        (2022, "1,000", "10"),
        (2023, "1,100", "11"),
        (2025, "1,200", "12"),
    ):
        rows.append(
            analytical_row(
                year,
                "01",
                "ALABAMA",
                "100",
                "reported",
                a_production,
                "reported",
                a_yield,
                "reported",
            )
        )
    for year in (2022, 2023):
        rows.append(
            analytical_row(
                year,
                "02",
                "ALASKA",
                "" if year == 2022 else "50",
                "suppressed" if year == 2022 else "reported",
                "500",
                "reported",
                "5",
                "reported",
            )
        )
        rows.append(
            analytical_row(
                year,
                "OTHER_STATES",
                "OTHER STATES",
                "50",
                "reported",
                "300",
                "reported",
                "6",
                "reported",
            )
        )
    return sorted(rows, key=lambda row: (row["year"], row["geographic_label"]))


def write_input(path: Path, rows: list[dict[str, str | int]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_fixture(tmp_path: Path) -> tuple[dict, Path, Path]:
    input_path = tmp_path / "input.csv"
    output_dir = tmp_path / "analytics"
    report_path = tmp_path / "insights.md"
    write_input(input_path, fixture_rows())
    results = run_analytics(input_path, output_dir, report_path)
    return results, output_dir, report_path


def test_suppression_and_geographic_coverage_are_preserved(tmp_path: Path) -> None:
    results, output_dir, _ = run_fixture(tmp_path)

    alaska_2022 = next(
        row
        for row in results["state_year_analytics.csv"]
        if row["year"] == 2022 and row["geographic_label"] == "ALASKA"
    )
    assert alaska_2022["harvested_acres_status"] == "suppressed"
    assert alaska_2022["harvested_acres"] is None

    coverage_2022 = results["coverage.csv"][0]
    assert coverage_2022["observed_geography_rows"] == 3
    assert coverage_2022["observed_state_rows"] == 2
    assert coverage_2022["other_states_rows"] == 1
    assert coverage_2022["suppressed_measure_values"] == 1

    concentration_2022 = results["concentration.csv"][0]
    assert concentration_2022["states_with_reported_production"] == 2
    assert "OTHER STATES" not in (output_dir / "concentration.csv").read_text(
        encoding="utf-8"
    )
    concentration_header = (output_dir / "concentration.csv").read_text(
        encoding="utf-8"
    ).splitlines()[0]
    assert "observed_production" in concentration_header
    assert "national" not in concentration_header


def test_year_over_year_requires_consecutive_reported_years(tmp_path: Path) -> None:
    results, _, _ = run_fixture(tmp_path)
    comparisons = results["year_over_year.csv"]
    alabama_2023 = next(
        row
        for row in comparisons
        if row["year"] == 2023 and row["geographic_label"] == "ALABAMA"
    )
    alabama_2025 = next(
        row
        for row in comparisons
        if row["year"] == 2025 and row["geographic_label"] == "ALABAMA"
    )

    assert alabama_2023["production_change_cwt"] == 100
    assert alabama_2023["yield_change_cwt_per_acre"] == 1
    assert alabama_2025["previous_year"] == 2023
    assert alabama_2025["production_change_cwt"] is None
    assert alabama_2025["yield_change_cwt_per_acre"] is None
    assert results["acreage_yield_relationship.csv"][0]["year"] == 2023
    assert (
        results["acreage_yield_relationship.csv"][0][
            "complete_state_observations"
        ]
        == 2
    )


def test_analytics_outputs_are_deterministic(tmp_path: Path) -> None:
    _, first_dir, first_report = run_fixture(tmp_path / "first")
    _, second_dir, second_report = run_fixture(tmp_path / "second")

    for filename in (
        "state_year_analytics.csv",
        "year_over_year.csv",
        "coverage.csv",
        "concentration.csv",
        "acreage_yield_relationship.csv",
    ):
        assert (first_dir / filename).read_bytes() == (second_dir / filename).read_bytes()
    assert first_report.read_bytes() == second_report.read_bytes()


def test_suppressed_values_cannot_contain_numeric_values(tmp_path: Path) -> None:
    input_path = tmp_path / "invalid.csv"
    rows = fixture_rows()
    suppressed = next(
        row for row in rows
        if row["year"] == 2022 and row["geographic_label"] == "ALASKA"
    )
    suppressed["harvested_acres"] = "0"
    write_input(input_path, rows)

    with pytest.raises(AnalyticsError, match="status/value semantics"):
        run_analytics(
            input_path,
            tmp_path / "analytics",
            tmp_path / "insights.md",
        )
