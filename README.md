# 🎃 Halloween Intelligence

## Mapping America’s Pumpkin Economy

Pumpkins are produced across the United States, but production, acreage and market orientation are not evenly distributed.

This project develops a reproducible analytical pipeline using public USDA data to examine the geography, historical performance, productivity and concentration of the U.S. pumpkin economy.

## Implemented functionality

The local Python ingestion pipeline:

- reads the checked-in USDA CSV from `data/raw/usda_pumpkin_production_raw.csv`;
- validates the source schema, measures, years, business keys and numeric values;
- parses comma-formatted numbers and preserves decimal precision;
- preserves literal `(D)` values as `suppressed` status rather than converting them to zero;
- pivots three USDA measures to one row per year and geographic label;
- preserves `OTHER STATES`, uneven geographic coverage and source-row traceability;
- reconciles all source records against the processed output.

Milestone 2 adds reproducible DuckDB models that use the processed dataset as
their input. No paid cloud service is used, and the raw dataset is not modified.

## Setup

Requires Python 3.11 or newer.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[test]"
```

## Run the pipeline

From the repository root:

```bash
python -m pumpkin_intelligence.cli
```

The default output is `data/processed/pumpkin_analytical.csv`. Custom paths are supported:

```bash
python -m pumpkin_intelligence.cli --input data/raw/usda_pumpkin_production_raw.csv --output data/processed/pumpkin_analytical.csv
```

## SQL analytics

Install the project's DuckDB dependency as part of the setup above, then run:

```bash
python -m pumpkin_intelligence.analytics
```

The analytics command validates value/status semantics before creating an
in-memory DuckDB connection. It loads the processed CSV as text, applies the
version-controlled SQL models in
[`src/pumpkin_intelligence/sql/`](src/pumpkin_intelligence/sql/), and writes:

- `data/processed/analytics/state_year_analytics.csv`: reported state acreage,
  production, yield, observed-production ranks and an acreage-times-yield
  consistency check;
- `data/processed/analytics/year_over_year.csv`: state-level changes only when
  both observations are reported in adjacent calendar years;
- `data/processed/analytics/coverage.csv`: observed state/geography counts,
  measure coverage and suppressed-value counts for each year;
- `data/processed/analytics/concentration.csv`: top-state and top-five shares
  and a concentration index within the observed state subset;
- `data/processed/analytics/acreage_yield_relationship.csv`: within-year
  acreage/production and yield/production correlations where at least two
  states have all measures reported;
- `reports/business_insights.md`: business findings generated from those SQL
  results.

The command accepts `--input`, `--output-dir`, and `--report` to override the
default paths. Outputs are sorted and generated without timestamps, so
re-running against the same input produces byte-identical files.

### Analytical methodology and verified findings

SQL model layers retain the original value-status columns and convert a value
to a number only when its status is `reported`. Suppressed (`(D)`) and blank
values stay null and are separately identified. State-level sums and
concentration calculations exclude `OTHER STATES`; no absent state-years are
filled in. Each annual comparison requires the state to have reported values
in both adjacent years. Production sums and shares are explicitly measures of
observed state records, not estimates of complete U.S. production.

The generated [business insights report](reports/business_insights.md)
contains the calculated production and yield comparisons, acreage/yield
coverage and within-year correlations, latest-year observed-state
concentration, and coverage limitations. Correlations are descriptive
within-year associations, not causal estimates.
The exact values in that file are produced by the SQL against the checked-in
USDA data rather than hand-entered estimates.

## Run the tests

```bash
python -m pytest -q
```

CI runs the full test suite and the analytics command, and archives the
generated SQL outputs as a workflow artifact.

## Output schema

The analytical dataset is one record per `(year, geographic_label)`. It contains:

- `year`
- `geographic_identifier`
- `geographic_label`
- `harvested_acres`
- `harvested_acres_status`
- `production_cwt`
- `production_cwt_status`
- `yield_cwt_per_acre`
- `yield_cwt_per_acre_status`
- `source_row_numbers`
- `source_record_count`

See [`docs/data_dictionary.md`](docs/data_dictionary.md) for definitions and status semantics.

## Data limitations

- The source is an annual USDA dataset with uneven geographic coverage. The
  number of states observed varies by year; annual observed-state aggregates
  are not national totals and should not be compared as if coverage were
  complete and constant.
- Missing observations are not invented.
- `(D)` values are disclosed by the source as suppressed in the sense represented in the supplied CSV. This pipeline preserves the literal suppression status without assigning a USDA disclosure-code meaning beyond the source text.
- `OTHER STATES` is retained as a geographic label.
- The pipeline does not claim independent USDA source verification.
- Concentration percentages use only named states with reported production in
  each year, and are not national market shares. `OTHER STATES` is preserved in
  coverage reporting but not treated as an individual state.
- Year-over-year changes require reported values in adjacent calendar years.
  Missing, suppressed and absent observations do not produce changes.
- Yield is the USDA-reported measure. The acreage-times-yield output is only a
  descriptive consistency check and may differ from production due to rounding.

## USDA attribution

The raw data is attributed to the USDA National Agricultural Statistics Service Quick Stats source identified in [`data/raw/source_metadata.md`](data/raw/source_metadata.md). The repository retains the raw source CSV and applies transformations only through reproducible Python code.
