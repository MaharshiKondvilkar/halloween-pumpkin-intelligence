SELECT COUNT(*)
FROM analytical
WHERE harvested_acres_status NOT IN ('reported', 'missing', 'suppressed')
   OR harvested_acres_status IS NULL
   OR production_cwt_status NOT IN ('reported', 'missing', 'suppressed')
   OR production_cwt_status IS NULL
   OR yield_cwt_per_acre_status NOT IN ('reported', 'missing', 'suppressed')
   OR yield_cwt_per_acre_status IS NULL
   OR (
       harvested_acres_status = 'reported'
       AND TRY_CAST(NULLIF(harvested_acres, '') AS DECIMAL(18, 3)) IS NULL
   )
   OR (
       production_cwt_status = 'reported'
       AND TRY_CAST(NULLIF(production_cwt, '') AS DECIMAL(18, 3)) IS NULL
   )
   OR (
       yield_cwt_per_acre_status = 'reported'
       AND TRY_CAST(NULLIF(yield_cwt_per_acre, '') AS DECIMAL(18, 3)) IS NULL
   )
   OR (
       harvested_acres_status <> 'reported'
       AND NULLIF(harvested_acres, '') IS NOT NULL
   )
   OR (
       production_cwt_status <> 'reported'
       AND NULLIF(production_cwt, '') IS NOT NULL
   )
   OR (
       yield_cwt_per_acre_status <> 'reported'
       AND NULLIF(yield_cwt_per_acre, '') IS NOT NULL
   );
