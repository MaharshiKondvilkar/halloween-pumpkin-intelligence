## Included

- USDA-reported pumpkin production, harvested acreage and yield
- State-level rankings and observed-state aggregation
- Year-over-year changes for reported observations in adjacent years only
- Geographic concentration within the observed state subset

## Excluded

- Farm-level private information
- Retail pumpkin sales
- Consumer purchase behavior
- Halloween spending
- Weather causality
- Price forecasting
- Unverified commercial datasets

## SQL modeling and interpretation

DuckDB reads the checked-in processed CSV as text, validates statuses against
values, then executes the SQL models stored in
`src/pumpkin_intelligence/sql/`. SQL casts reported values only; `suppressed`
and `missing` remain null. `OTHER STATES` is retained in annual coverage but
excluded from state-only metrics.

There are no imputed state-years. Uneven coverage means observed-state
production sums and concentration shares are descriptive of the records
available for each year, not complete national totals or market shares.
Year-over-year values are null when an exact prior-year observation or a
reported measure is unavailable. The generated `reports/business_insights.md`
is derived from the SQL outputs and records the actual calculated findings.

Run the end-to-end analytics with `python -m pumpkin_intelligence.analytics`.
