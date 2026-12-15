# 🎃 Halloween Intelligence

## Mapping America’s Pumpkin Economy

Pumpkins are produced across the United States, but production, acreage and market orientation are not evenly distributed.

This project develops a reproducible analytical pipeline using public USDA data to examine the geography, historical performance, productivity and concentration of the U.S. pumpkin economy.

## Implemented functionality

Milestone 1 provides a local Python pipeline that:

- reads the checked-in USDA CSV from `data/raw/usda_pumpkin_production_raw.csv`;
- validates the source schema, measures, years, business keys and numeric values;
- parses comma-formatted numbers and preserves decimal precision;
- preserves literal `(D)` values as `suppressed` status rather than converting them to zero;
- pivots three USDA measures to one row per year and geographic label;
- preserves `OTHER STATES`, uneven geographic coverage and source-row traceability;
- reconciles all source records against the processed output.

No external API or cloud service is used. The raw dataset is not modified.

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

## Run the tests

```bash
python -m pytest -q
```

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

- The source is an annual, state-level USDA dataset with uneven geographic coverage.
- Missing observations are not invented.
- `(D)` values are disclosed by the source as suppressed in the sense represented in the supplied CSV. This pipeline preserves the literal suppression status without assigning a USDA disclosure-code meaning beyond the source text.
- `OTHER STATES` is retained as a geographic label.
- The pipeline does not claim independent USDA source verification.
- Because geographic coverage is incomplete, this milestone does not calculate misleading production shares or other aggregate indicators that depend on complete coverage.

## USDA attribution

The raw data is attributed to the USDA National Agricultural Statistics Service Quick Stats source identified in [`data/raw/source_metadata.md`](data/raw/source_metadata.md). The repository retains the raw source CSV and applies transformations only through reproducible Python code.
