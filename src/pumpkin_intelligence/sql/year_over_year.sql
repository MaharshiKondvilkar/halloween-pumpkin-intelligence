SELECT
    year,
    geographic_identifier,
    geographic_label,
    previous_year,
    production_cwt,
    previous_production_cwt,
    production_change_cwt,
    production_change_pct,
    yield_cwt_per_acre,
    previous_yield_cwt_per_acre,
    yield_change_cwt_per_acre
FROM state_year_comparisons
ORDER BY year, geographic_label;
