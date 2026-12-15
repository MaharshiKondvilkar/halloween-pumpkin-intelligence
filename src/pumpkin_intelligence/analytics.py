"""Reproducible DuckDB models and business insights for the analytical dataset."""

from __future__ import annotations

import argparse
import csv
import sys
from decimal import Decimal
from importlib.resources import files
from pathlib import Path
from typing import Any

import duckdb


class AnalyticsError(ValueError):
    """Raised when analytical inputs violate the expected data contract."""


QUERIES = {
    "state_year_analytics.csv": "state_year.sql",
    "year_over_year.csv": "year_over_year.sql",
    "coverage.csv": "coverage.sql",
    "concentration.csv": "concentration.sql",
    "acreage_yield_relationship.csv": "acreage_yield_relationship.sql",
}


def _sql_text(filename: str) -> str:
    return files("pumpkin_intelligence").joinpath("sql", filename).read_text(
        encoding="utf-8"
    )


def _query_rows(connection: duckdb.DuckDBPyConnection, filename: str) -> list[dict[str, Any]]:
    cursor = connection.execute(_sql_text(filename))
    columns = [description[0] for description in cursor.description]
    return [dict(zip(columns, values, strict=True)) for values in cursor.fetchall()]


def _csv_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return format(value, "f")
    return str(value)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise AnalyticsError(f"SQL query returned no rows for {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(rows[0]),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(
            {key: _csv_value(value) for key, value in row.items()} for row in rows
        )


def _as_int(value: Any) -> int:
    return int(value)


def _as_float(value: Any) -> float:
    return float(value)


def _percent(value: Any) -> str:
    return f"{_as_float(value) * 100:.1f}%"


def _correlation(value: Any) -> str:
    return "not defined" if value is None else f"{_as_float(value):.3f}"


def _build_report(
    results: dict[str, list[dict[str, Any]]],
) -> str:
    coverage = results["coverage.csv"]
    comparisons = results["year_over_year.csv"]
    concentration = results["concentration.csv"]

    earliest, latest = coverage[0], coverage[-1]
    production_comparable = [
        row for row in comparisons if row["production_change_cwt"] is not None
    ]
    yield_comparable = [
        row for row in comparisons if row["yield_change_cwt_per_acre"] is not None
    ]
    production_increases = sum(
        row["production_change_cwt"] > 0 for row in production_comparable
    )
    production_decreases = sum(
        row["production_change_cwt"] < 0 for row in production_comparable
    )
    yield_increases = sum(
        row["yield_change_cwt_per_acre"] > 0 for row in yield_comparable
    )
    yield_decreases = sum(
        row["yield_change_cwt_per_acre"] < 0 for row in yield_comparable
    )
    yield_unchanged = len(yield_comparable) - yield_increases - yield_decreases

    yield_improvements_by_state: dict[str, int] = {}
    for row in yield_comparable:
        if row["yield_change_cwt_per_acre"] > 0:
            label = row["geographic_label"]
            yield_improvements_by_state[label] = (
                yield_improvements_by_state.get(label, 0) + 1
            )
    leading_improvements = sorted(
        yield_improvements_by_state.items(),
        key=lambda item: (-item[1], item[0]),
    )[:3]

    latest_concentration = concentration[-1]
    relationship_rows = results["acreage_yield_relationship.csv"]
    latest_relationship = next(
        (row for row in reversed(relationship_rows) if row["year"] is not None),
        None,
    )
    complete_acreage_yield = sum(
        row["harvested_acres_status"] == "reported"
        and row["production_cwt_status"] == "reported"
        and row["yield_cwt_per_acre_status"] == "reported"
        for row in results["state_year_analytics.csv"]
    )
    suppressed = sum(_as_int(row["suppressed_measure_values"]) for row in coverage)

    improvement_text = (
        ", ".join(f"{state} ({count})" for state, count in leading_improvements)
        if leading_improvements
        else "none observed"
    )
    return "\n".join(
        [
            "# Reproducible business insights",
            "",
            "Generated from the checked-in USDA analytical CSV with DuckDB. All",
            "production aggregates and concentration shares below describe only",
            "the named state observations available for that year; they are not",
            "national totals or national market shares.",
            "",
            "## Findings",
            "",
            (
                f"- **Production trend:** Across {len(production_comparable):,} "
                "consecutive, state-level year-over-year pairs with reported "
                f"production in both years, production increased in "
                f"{production_increases:,}, decreased in {production_decreases:,}, "
                f"and was unchanged in "
                f"{len(production_comparable) - production_increases - production_decreases:,}. "
                "These are paired state observations, not a national time series."
            ),
            (
                f"- **Productivity:** Among {len(yield_comparable):,} consecutive "
                "state-year pairs with reported yield in both years, yield "
                f"increased in {yield_increases:,} and decreased in "
                f"{yield_decreases:,}, and was unchanged in {yield_unchanged:,}. "
                "States with the most positive annual changes (count of "
                f"increases) were: {improvement_text}."
            ),
            (
                f"- **Acreage, yield and production:** "
                f"{complete_acreage_yield:,} state-year records have reported "
                "values for all three USDA measures. The state-year output keeps "
                "these measures together and includes acreage multiplied by "
                "reported yield as a rounding/consistency check; it is not a "
                "replacement for reported production."
            ),
            (
                (
                    f"- **Within-year relationship:** In the latest year with at "
                    f"least two complete state observations "
                    f"({latest_relationship['year']}, "
                    f"n={_as_int(latest_relationship['complete_state_observations'])}), "
                    "the Pearson correlation of acreage with production was "
                    f"{_correlation(latest_relationship['acreage_production_correlation'])} "
                    "and of reported yield with production was "
                    f"{_correlation(latest_relationship['yield_production_correlation'])}. "
                    "These are descriptive within-year associations, not causal "
                    "effects."
                )
                if latest_relationship
                else "- **Within-year relationship:** No year has at least two state observations with all three measures reported; a within-year correlation is not available."
            ),
            (
                f"- **Observed geographic concentration in {latest_concentration['year']}:** "
                f"{_as_int(latest_concentration['states_with_reported_production'])} "
                "states reported production. "
                f"{latest_concentration['largest_observed_state']} accounted for "
                f"{_percent(latest_concentration['largest_state_share_of_observed_production'])} "
                "of the production reported by those states; the top five "
                f"accounted for "
                f"{_percent(latest_concentration['top_five_state_share_of_observed_production'])}. "
                "Both percentages use only the observed state subset."
            ),
            "",
            "## Coverage and limitations",
            "",
            (
                f"- The earliest year ({earliest['year']}) contains "
                f"{_as_int(earliest['observed_state_rows'])} state observations; "
                f"the latest year ({latest['year']}) contains "
                f"{_as_int(latest['observed_state_rows'])}. Coverage is not "
                "complete or constant, so year-to-year sums and shares cannot "
                "be interpreted as national change."
            ),
            (
                f"- The input contains {suppressed:,} suppressed measure values. "
                "Suppressed and missing values remain null with distinct statuses "
                "and are excluded from calculations that require reported values."
            ),
            "- Absent state-years are not generated or interpolated. Year-over-year changes require reported values in adjacent calendar years; gaps produce null changes.",
            "- `OTHER STATES` is preserved in coverage but excluded from state rankings, sums and concentration denominators because it is not an individual state.",
            "- Findings are descriptive, based only on the supplied USDA extract, and do not establish causes or independently verify the source.",
            "",
            "## Reproduce",
            "",
            "```bash",
            "python -m pumpkin_intelligence.cli",
            "python -m pumpkin_intelligence.analytics",
            "```",
            "",
        ]
    )


def run_analytics(
    input_path: str | Path = "data/processed/pumpkin_analytical.csv",
    output_dir: str | Path = "data/processed/analytics",
    report_path: str | Path = "reports/business_insights.md",
) -> dict[str, list[dict[str, Any]]]:
    """Execute version-controlled SQL models and write deterministic outputs."""
    input_file = Path(input_path)
    if not input_file.is_file():
        raise AnalyticsError(f"Analytical input not found: {input_file}")

    connection = duckdb.connect(":memory:")
    try:
        connection.read_csv(
            str(input_file),
            header=True,
            all_varchar=True,
            nullstr="",
        ).create_view("analytical")
        invalid_rows = connection.execute(_sql_text("validate_analytical.sql")).fetchone()[0]
        if invalid_rows:
            raise AnalyticsError(
                f"{invalid_rows} analytical row(s) violate status/value semantics"
            )

        connection.execute(_sql_text("models.sql"))
        results = {
            output_name: _query_rows(connection, query_file)
            for output_name, query_file in QUERIES.items()
        }
    finally:
        connection.close()

    destination = Path(output_dir)
    for filename, rows in results.items():
        _write_csv(destination / filename, rows)

    report = Path(report_path)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(_build_report(results), encoding="utf-8")
    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build reproducible DuckDB pumpkin analytics and insights."
    )
    parser.add_argument(
        "--input",
        default="data/processed/pumpkin_analytical.csv",
        help="Processed analytical CSV path",
    )
    parser.add_argument(
        "--output-dir",
        default="data/processed/analytics",
        help="Directory for generated SQL output CSVs",
    )
    parser.add_argument(
        "--report",
        default="reports/business_insights.md",
        help="Generated business insights Markdown path",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        results = run_analytics(args.input, args.output_dir, args.report)
    except (AnalyticsError, duckdb.Error, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(
        "Analytics complete: "
        + ", ".join(f"{len(rows)} {filename}" for filename, rows in results.items())
        + f"; report: {Path(args.report)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
