SELECT
    geography.year,
    COUNT(*) AS observed_geography_rows,
    COUNT(*) FILTER (WHERE geography.is_state) AS observed_state_rows,
    COUNT(*) FILTER (WHERE geography.is_state
        AND geography.production_cwt_status = 'reported')
        AS states_with_reported_production,
    COUNT(*) FILTER (WHERE geography.is_state
        AND geography.harvested_acres_status = 'reported')
        AS states_with_reported_acres,
    COUNT(*) FILTER (WHERE geography.is_state
        AND geography.yield_cwt_per_acre_status = 'reported')
        AS states_with_reported_yield,
    COUNT(*) FILTER (WHERE geography.geographic_label = 'OTHER STATES')
        AS other_states_rows,
    SUM(
        (geography.harvested_acres_status = 'suppressed')::INTEGER
        + (geography.production_cwt_status = 'suppressed')::INTEGER
        + (geography.yield_cwt_per_acre_status = 'suppressed')::INTEGER
    ) AS suppressed_measure_values
FROM geography_metrics AS geography
GROUP BY geography.year
ORDER BY geography.year;
