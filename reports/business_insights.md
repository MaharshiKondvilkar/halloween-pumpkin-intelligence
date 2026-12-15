# Reproducible business insights

Generated from the checked-in USDA analytical CSV with DuckDB. All
production aggregates and concentration shares below describe only
the named state observations available for that year; they are not
national totals or national market shares.

## Findings

- **Production trend:** Across 206 consecutive, state-level year-over-year pairs with reported production in both years, production increased in 102, decreased in 104, and was unchanged in 0. These are paired state observations, not a national time series.
- **Productivity:** Among 206 consecutive state-year pairs with reported yield in both years, yield increased in 96 and decreased in 97, and was unchanged in 13. States with the most positive annual changes (count of increases) were: MICHIGAN (14), CALIFORNIA (13), PENNSYLVANIA (13).
- **Acreage, yield and production:** 225 state-year records have reported values for all three USDA measures. The state-year output keeps these measures together and includes acreage multiplied by reported yield as a rounding/consistency check; it is not a replacement for reported production.
- **Within-year relationship:** In the latest year with at least two complete state observations (2025, n=11), the Pearson correlation of acreage with production was 0.967 and of reported yield with production was 0.838. These are descriptive within-year associations, not causal effects.
- **Observed geographic concentration in 2025:** 11 states reported production. ILLINOIS accounted for 39.5% of the production reported by those states; the top five accounted for 77.9%. Both percentages use only the observed state subset.

## Coverage and limitations

- The earliest year (2000) contains 6 state observations; the latest year (2025) contains 13. Coverage is not complete or constant, so year-to-year sums and shares cannot be interpreted as national change.
- The input contains 30 suppressed measure values. Suppressed and missing values remain null with distinct statuses and are excluded from calculations that require reported values.
- Absent state-years are not generated or interpolated. Year-over-year changes require reported values in adjacent calendar years; gaps produce null changes.
- `OTHER STATES` is preserved in coverage but excluded from state rankings, sums and concentration denominators because it is not an individual state.
- Findings are descriptive, based only on the supplied USDA extract, and do not establish causes or independently verify the source.

## Reproduce

```bash
python -m pumpkin_intelligence.cli
python -m pumpkin_intelligence.analytics
```
