SELECT
    year,
    states_with_reported_production,
    largest_observed_state,
    largest_state_share_of_observed_production,
    top_five_state_share_of_observed_production,
    observed_state_production_hhi
FROM annual_state_concentration
ORDER BY year;
