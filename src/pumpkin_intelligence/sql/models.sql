CREATE OR REPLACE TEMP VIEW geography_metrics AS
SELECT
    CAST(year AS INTEGER) AS year,
    geographic_identifier,
    geographic_label,
    geographic_label <> 'OTHER STATES' AS is_state,
    harvested_acres_status,
    CASE
        WHEN harvested_acres_status = 'reported'
        THEN TRY_CAST(NULLIF(harvested_acres, '') AS DECIMAL(18, 3))
    END AS harvested_acres,
    production_cwt_status,
    CASE
        WHEN production_cwt_status = 'reported'
        THEN TRY_CAST(NULLIF(production_cwt, '') AS DECIMAL(18, 3))
    END AS production_cwt,
    yield_cwt_per_acre_status,
    CASE
        WHEN yield_cwt_per_acre_status = 'reported'
        THEN TRY_CAST(NULLIF(yield_cwt_per_acre, '') AS DECIMAL(18, 3))
    END AS yield_cwt_per_acre
FROM analytical;

CREATE OR REPLACE TEMP VIEW state_year_metrics AS
SELECT *
FROM geography_metrics
WHERE is_state;

CREATE OR REPLACE TEMP VIEW ranked_state_year AS
SELECT
    *,
    RANK() OVER (
        PARTITION BY year
        ORDER BY production_cwt DESC NULLS LAST
    ) AS production_rank
FROM state_year_metrics;

CREATE OR REPLACE TEMP VIEW state_year_comparisons AS
WITH lagged AS (
    SELECT
        *,
        LAG(year) OVER state_history AS previous_year,
        LAG(production_cwt) OVER state_history AS previous_production_cwt,
        LAG(production_cwt_status) OVER state_history AS previous_production_status,
        LAG(yield_cwt_per_acre) OVER state_history AS previous_yield_cwt_per_acre,
        LAG(yield_cwt_per_acre_status) OVER state_history AS previous_yield_status
    FROM state_year_metrics
    WINDOW state_history AS (
        PARTITION BY geographic_identifier
        ORDER BY year
    )
)
SELECT
    year,
    geographic_identifier,
    geographic_label,
    previous_year,
    production_cwt,
    previous_production_cwt,
    CASE
        WHEN previous_year = year - 1
            AND production_cwt_status = 'reported'
            AND previous_production_status = 'reported'
        THEN production_cwt - previous_production_cwt
    END AS production_change_cwt,
    CASE
        WHEN previous_year = year - 1
            AND production_cwt_status = 'reported'
            AND previous_production_status = 'reported'
            AND previous_production_cwt > 0
        THEN 100.0 * (production_cwt - previous_production_cwt)
            / previous_production_cwt
    END AS production_change_pct,
    yield_cwt_per_acre,
    previous_yield_cwt_per_acre,
    CASE
        WHEN previous_year = year - 1
            AND yield_cwt_per_acre_status = 'reported'
            AND previous_yield_status = 'reported'
        THEN yield_cwt_per_acre - previous_yield_cwt_per_acre
    END AS yield_change_cwt_per_acre
FROM lagged;

CREATE OR REPLACE TEMP VIEW annual_observed_production AS
SELECT
    year,
    COUNT(*) AS observed_state_rows,
    COUNT(*) FILTER (WHERE production_cwt_status = 'reported')
        AS states_with_reported_production,
    SUM(production_cwt) FILTER (WHERE production_cwt_status = 'reported')
        AS observed_state_production_cwt,
    COUNT(*) FILTER (WHERE harvested_acres_status = 'reported')
        AS states_with_reported_acres,
    SUM(harvested_acres) FILTER (WHERE harvested_acres_status = 'reported')
        AS observed_state_harvested_acres
FROM state_year_metrics
GROUP BY year;

CREATE OR REPLACE TEMP VIEW annual_state_concentration AS
WITH state_shares AS (
    SELECT
        year,
        geographic_label,
        production_cwt,
        production_cwt / SUM(production_cwt) OVER (PARTITION BY year)
            AS observed_state_production_share,
        RANK() OVER (
            PARTITION BY year
            ORDER BY production_cwt DESC
        ) AS production_rank,
        COUNT(*) OVER (PARTITION BY year) AS states_with_reported_production
    FROM state_year_metrics
    WHERE production_cwt_status = 'reported'
)
SELECT
    year,
    MAX(states_with_reported_production) AS states_with_reported_production,
    MAX(geographic_label) FILTER (WHERE production_rank = 1)
        AS largest_observed_state,
    MAX(observed_state_production_share) FILTER (WHERE production_rank = 1)
        AS largest_state_share_of_observed_production,
    SUM(observed_state_production_share) FILTER (WHERE production_rank <= 5)
        AS top_five_state_share_of_observed_production,
    SUM(observed_state_production_share * observed_state_production_share)
        * 10000 AS observed_state_production_hhi
FROM state_shares
GROUP BY year;
