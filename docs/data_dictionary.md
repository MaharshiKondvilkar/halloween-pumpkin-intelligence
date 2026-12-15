# Pumpkin Analytical Dataset Data Dictionary

The processed dataset is `data/processed/pumpkin_analytical.csv`.

| Column | Type | Meaning |
|---|---|---|
| `year` | integer | USDA reporting year |
| `geographic_identifier` | string | State ANSI code; `OTHER_STATES` for OTHER STATES |
| `geographic_label` | string | Source USDA state or aggregate geographic label |
| `harvested_acres` | decimal or empty | USDA harvested acres |
| `harvested_acres_status` | enum | `reported`, `missing`, or `suppressed` |
| `production_cwt` | decimal or empty | USDA production in hundredweight (CWT) |
| `production_cwt_status` | enum | `reported`, `missing`, or `suppressed` |
| `yield_cwt_per_acre` | decimal or empty | USDA yield in CWT per acre |
| `yield_cwt_per_acre_status` | enum | `reported`, `missing`, or `suppressed` |
| `source_row_numbers` | pipe-separated integers | Physical source CSV data-row numbers (header is row 1) |
| `source_record_count` | integer | Number of source records represented in this row |

## Status semantics

- `reported`: a numeric source value was parsed. Comma separators are removed and decimal precision is retained.
- `missing`: the source value is blank.
- `suppressed`: the source value is the literal `(D)` string. It is preserved as status only and is never stored as zero or an omitted numeric value.

## Coverage and keys

The analytical grain is one row per `(year, geographic_label)`. Geographic coverage is uneven across years and is not filled with invented observations. `OTHER STATES` remains an explicit source label and does not receive a State ANSI code. `source_record_count` reconciles the wide output to the input long-form records.

## SQL analytical outputs

The DuckDB outputs under `data/processed/analytics/` use state-year records,
except `coverage.csv`, which also reports the preserved `OTHER STATES` label.
`state_year_analytics.csv` exposes USDA-reported acreage, production and yield,
plus reported production rank and acreage multiplied by reported yield. The
latter is a consistency check, not an observed measure.

`year_over_year.csv` reports changes only where the previous record is exactly
the preceding calendar year and both corresponding values are reported.
`coverage.csv` counts observed geography and reported measure values. The
concentration output's shares and HHI use only named states with reported
production in that year. They do not represent national shares or totals.
