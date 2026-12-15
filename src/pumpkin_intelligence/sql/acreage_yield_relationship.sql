WITH yearly_relationships AS (
    SELECT
        year,
        COUNT(*) AS complete_state_observations,
        CORR(harvested_acres, production_cwt)
            AS acreage_production_correlation,
        CORR(yield_cwt_per_acre, production_cwt)
            AS yield_production_correlation,
        AVG(ABS(production_cwt - harvested_acres * yield_cwt_per_acre))
            AS mean_absolute_production_rounding_difference_cwt
    FROM state_year_metrics
    WHERE harvested_acres_status = 'reported'
      AND production_cwt_status = 'reported'
      AND yield_cwt_per_acre_status = 'reported'
    GROUP BY year
    HAVING COUNT(*) >= 2
)
SELECT *
FROM yearly_relationships
UNION ALL
SELECT
    NULL::INTEGER,
    NULL::BIGINT,
    NULL::DOUBLE,
    NULL::DOUBLE,
    NULL::DOUBLE
WHERE NOT EXISTS (SELECT 1 FROM yearly_relationships)
ORDER BY year NULLS LAST;
