-- ============================================================
-- Cluster Performance Analysis
-- Usage: monthly SND committee report; cluster strategy review
-- ============================================================

-- 1. Cluster scorecard — FY 2024 averages
WITH cluster_rev AS (
    SELECT
        s.cluster_id,
        s.cluster_name,
        s.cluster_tier,
        COUNT(DISTINCT s.store_id)                          AS active_store_count,
        AVG(p.revenue_actual_vnd_m)                        AS avg_monthly_rev,
        PERCENTILE_CONT(0.5) WITHIN GROUP
            (ORDER BY p.revenue_actual_vnd_m)              AS median_monthly_rev,
        AVG(p.ebitda_margin_pct)                           AS avg_ebitda_margin,
        AVG(p.rent_to_revenue_pct)                         AS avg_rtr,
        AVG(p.variance_pct)                                AS avg_variance_vs_fcst,
        SUM(p.revenue_actual_vnd_m)                        AS total_rev_12m
    FROM fact_store_performance  p
    JOIN dim_store               s  ON p.store_id = s.store_id
    WHERE p.year_month BETWEEN '2024-01' AND '2024-12'
      AND s.status = 'Active'
    GROUP BY s.cluster_id, s.cluster_name, s.cluster_tier
),
cluster_targets AS (
    SELECT
        c.cluster_id,
        c.store_target,
        c.cluster_status,
        cr.active_store_count,
        ROUND(cr.active_store_count::NUMERIC / c.store_target * 100, 1) AS saturation_pct,
        GREATEST(c.store_target - cr.active_store_count, 0)             AS nso_slots_remaining
    FROM dim_cluster c
    JOIN cluster_rev cr ON c.cluster_id = cr.cluster_id
)
SELECT
    cr.cluster_id,
    cr.cluster_name,
    cr.cluster_tier,
    ct.cluster_status,
    ct.active_store_count,
    ct.store_target,
    ct.saturation_pct,
    ct.nso_slots_remaining,
    ROUND(cr.avg_monthly_rev, 1)        AS avg_monthly_rev_vnd_m,
    ROUND(cr.median_monthly_rev, 1)     AS median_monthly_rev_vnd_m,
    ROUND(cr.avg_ebitda_margin, 1)      AS avg_ebitda_margin_pct,
    ROUND(cr.avg_rtr, 1)               AS avg_rent_to_revenue_pct,
    ROUND(cr.avg_variance_vs_fcst, 1)  AS avg_variance_vs_fcst_pct,
    ROUND(cr.total_rev_12m, 0)         AS total_revenue_2024_vnd_m
FROM cluster_rev   cr
JOIN cluster_targets ct ON cr.cluster_id = ct.cluster_id
ORDER BY cr.avg_monthly_rev DESC;


-- 2. Cluster performance trend — monthly, rolling 3-month avg
SELECT
    s.cluster_id,
    s.cluster_name,
    p.year_month,
    SUM(p.revenue_actual_vnd_m)                                           AS total_rev,
    SUM(p.revenue_forecast_vnd_m)                                         AS total_fcst,
    ROUND(AVG(SUM(p.revenue_actual_vnd_m))
          OVER (PARTITION BY s.cluster_id
                ORDER BY p.year_month
                ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1)            AS rolling_3m_avg,
    ROUND((SUM(p.revenue_actual_vnd_m) - SUM(p.revenue_forecast_vnd_m))
          / NULLIF(SUM(p.revenue_forecast_vnd_m), 0) * 100, 1)          AS variance_pct
FROM fact_store_performance  p
JOIN dim_store               s  ON p.store_id = s.store_id
WHERE s.status = 'Active'
  AND p.year_month >= '2023-01'
GROUP BY s.cluster_id, s.cluster_name, p.year_month
ORDER BY s.cluster_id, p.year_month;


-- 3. Underperforming stores by cluster (3+ consecutive months below -10%)
WITH monthly_flags AS (
    SELECT
        p.store_id,
        s.store_name,
        s.cluster_id,
        s.district,
        p.year_month,
        p.variance_pct,
        CASE WHEN p.variance_pct < -10 THEN 1 ELSE 0 END AS is_under,
        -- Consecutive streak counter (PostgreSQL window trick)
        ROW_NUMBER() OVER (PARTITION BY p.store_id ORDER BY p.year_month)
        - ROW_NUMBER() OVER (PARTITION BY p.store_id,
                                          CASE WHEN p.variance_pct < -10 THEN 1 ELSE 0 END
                             ORDER BY p.year_month)       AS streak_group
    FROM fact_store_performance  p
    JOIN dim_store               s  ON p.store_id = s.store_id
    WHERE p.year_month >= '2024-01'
      AND s.status = 'Active'
),
streaks AS (
    SELECT
        store_id, store_name, cluster_id, district, is_under, streak_group,
        COUNT(*) AS streak_len
    FROM monthly_flags
    WHERE is_under = 1
    GROUP BY store_id, store_name, cluster_id, district, is_under, streak_group
)
SELECT store_id, store_name, cluster_id, district, MAX(streak_len) AS max_consecutive_under_months
FROM   streaks
GROUP  BY store_id, store_name, cluster_id, district
HAVING MAX(streak_len) >= 3
ORDER  BY max_consecutive_under_months DESC;
