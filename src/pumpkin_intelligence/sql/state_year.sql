SELECT
    year,
    geographic_identifier,
    geographic_label,
    harvested_acres_status,
    harvested_acres,
    production_cwt_status,
    production_cwt,
    yield_cwt_per_acre_status,
    yield_cwt_per_acre,
    harvested_acres * yield_cwt_per_acre AS acreage_times_reported_yield_cwt,
    production_cwt - harvested_acres * yield_cwt_per_acre
        AS production_minus_acreage_times_yield_cwt,
    production_rank
FROM ranked_state_year
ORDER BY year, production_rank NULLS LAST, geographic_label;
