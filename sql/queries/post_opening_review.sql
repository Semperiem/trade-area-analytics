-- ============================================================
-- Post-Opening Performance Review Queries
-- Usage: quarterly review deck; NSO debrief
-- ============================================================

-- 1. Actual vs forecast by post-opening month cohort
SELECT
    p.post_opening_month,
    COUNT(DISTINCT p.store_id)                              AS store_count,
    ROUND(AVG(p.revenue_actual_vnd_m), 1)                  AS avg_actual_rev,
    ROUND(PERCENTILE_CONT(0.25) WITHIN GROUP
          (ORDER BY p.revenue_actual_vnd_m), 1)            AS p25_rev,
    ROUND(PERCENTILE_CONT(0.5)  WITHIN GROUP
          (ORDER BY p.revenue_actual_vnd_m), 1)            AS median_rev,
    ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP
          (ORDER BY p.revenue_actual_vnd_m), 1)            AS p75_rev,
    ROUND(AVG(p.revenue_forecast_vnd_m), 1)                AS avg_forecast_rev,
    ROUND(AVG(p.variance_pct), 1)                          AS avg_variance_pct,
    ROUND(AVG(p.ebitda_margin_pct), 1)                     AS avg_ebitda_margin,
    ROUND(AVG(p.rent_to_revenue_pct), 1)                   AS avg_rtr_pct
FROM fact_store_performance p
WHERE p.post_opening_month BETWEEN 1 AND 24
GROUP BY p.post_opening_month
ORDER BY p.post_opening_month;


-- 2. Individual store post-opening dashboard (substitute :store_id)
WITH store_monthly AS (
    SELECT
        p.*,
        s.store_name,
        s.cluster_id,
        s.cluster_tier,
        s.store_type,
        s.district,
        s.opening_date
    FROM fact_store_performance  p
    JOIN dim_store               s ON p.store_id = s.store_id
    WHERE p.store_id = :store_id           -- parameter
),
benchmark AS (
    SELECT
        post_opening_month,
        AVG(revenue_actual_vnd_m) AS network_avg_rev
    FROM fact_store_performance
    GROUP BY post_opening_month
)
SELECT
    sm.post_opening_month,
    sm.year_month,
    sm.revenue_actual_vnd_m,
    sm.revenue_forecast_vnd_m,
    sm.variance_pct,
    bm.network_avg_rev,
    ROUND(sm.revenue_actual_vnd_m / NULLIF(bm.network_avg_rev,0) * 100, 1) AS pct_of_network_avg,
    sm.ebitda_vnd_m,
    sm.ebitda_margin_pct,
    sm.rent_to_revenue_pct,
    sm.customer_count,
    sm.avg_ticket_vnd_k
FROM store_monthly sm
JOIN benchmark     bm ON sm.post_opening_month = bm.post_opening_month
ORDER BY sm.post_opening_month;


-- 3. Stores where actual exceeded forecast by ≥15% in first 12 months (best analog candidates)
SELECT
    s.store_id,
    s.store_name,
    s.cluster_id,
    s.cluster_tier,
    s.store_type,
    s.district,
    s.size_sqm,
    s.visibility_score,
    s.accessibility_score,
    s.nearby_competitors_500m,
    ROUND(AVG(p.revenue_actual_vnd_m), 1)   AS avg_rev_first_12m,
    ROUND(AVG(p.variance_pct), 1)           AS avg_variance_first_12m,
    ROUND(AVG(p.ebitda_margin_pct), 1)      AS avg_ebitda_first_12m,
    ROUND(AVG(p.rent_to_revenue_pct), 1)    AS avg_rtr_first_12m
FROM fact_store_performance  p
JOIN dim_store               s  ON p.store_id = s.store_id
WHERE p.post_opening_month BETWEEN 1 AND 12
  AND s.status = 'Active'
GROUP BY s.store_id, s.store_name, s.cluster_id, s.cluster_tier,
         s.store_type, s.district, s.size_sqm,
         s.visibility_score, s.accessibility_score, s.nearby_competitors_500m
HAVING AVG(p.variance_pct) >= 15
ORDER BY avg_variance_first_12m DESC;


-- 4. Quarterly summary for SND committee (parameterise year/quarter)
SELECT
    s.cluster_id,
    s.cluster_name,
    COUNT(DISTINCT p.store_id)                            AS active_stores,
    SUM(p.revenue_actual_vnd_m)                          AS total_rev_quarter,
    SUM(p.revenue_forecast_vnd_m)                        AS total_fcst_quarter,
    ROUND((SUM(p.revenue_actual_vnd_m) - SUM(p.revenue_forecast_vnd_m))
          / NULLIF(SUM(p.revenue_forecast_vnd_m),0) * 100, 1) AS quarter_variance_pct,
    ROUND(AVG(p.ebitda_margin_pct), 1)                   AS avg_ebitda_margin,
    ROUND(AVG(p.rent_to_revenue_pct), 1)                 AS avg_rtr,
    SUM(p.customer_count)                                AS total_customers
FROM fact_store_performance  p
JOIN dim_store               s  ON p.store_id = s.store_id
JOIN dim_date                d  ON p.date_key = d.date_key
WHERE d.year    = :year      -- e.g. 2024
  AND d.quarter = :quarter   -- e.g. 4
  AND s.status  = 'Active'
GROUP BY s.cluster_id, s.cluster_name
ORDER BY total_rev_quarter DESC;
