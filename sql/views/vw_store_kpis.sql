-- ============================================================
-- View: vw_store_kpis
-- Powers the Store Performance Power BI report page.
-- Refreshed daily via ETL; materialized in production.
-- ============================================================
CREATE OR REPLACE VIEW vw_store_kpis AS
WITH latest_12m AS (
    SELECT
        store_id,
        AVG(revenue_actual_vnd_m)    AS avg_rev_12m,
        SUM(revenue_actual_vnd_m)    AS total_rev_12m,
        AVG(ebitda_vnd_m)            AS avg_ebitda_12m,
        AVG(ebitda_margin_pct)       AS avg_ebitda_margin,
        AVG(rent_to_revenue_pct)     AS avg_rtr,
        AVG(variance_pct)            AS avg_variance,
        AVG(customer_count)          AS avg_daily_customers,
        AVG(avg_ticket_vnd_k)        AS avg_ticket_vnd_k,
        MAX(year_month)              AS latest_month
    FROM fact_store_performance
    WHERE year_month >= TO_CHAR(CURRENT_DATE - INTERVAL '12 months', 'YYYY-MM')
    GROUP BY store_id
),
latest_month AS (
    SELECT DISTINCT ON (store_id)
        store_id,
        revenue_actual_vnd_m   AS last_month_rev,
        revenue_forecast_vnd_m AS last_month_fcst,
        variance_pct           AS last_month_variance,
        ebitda_vnd_m           AS last_month_ebitda,
        post_opening_month
    FROM fact_store_performance
    ORDER BY store_id, year_month DESC
)
SELECT
    s.store_id,
    s.store_name,
    s.district,
    s.cluster_id,
    s.cluster_name,
    s.cluster_tier,
    s.store_type,
    s.size_sqm,
    s.opening_date,
    s.status,
    s.monthly_rent_vnd_m,
    s.capex_vnd_m,
    s.visibility_score,
    s.accessibility_score,
    s.nearby_competitors_500m,
    -- 12-month aggregates
    ROUND(l12.avg_rev_12m, 1)                               AS avg_monthly_rev_12m,
    ROUND(l12.total_rev_12m, 0)                             AS total_rev_12m,
    ROUND(l12.avg_ebitda_12m, 1)                            AS avg_monthly_ebitda_12m,
    ROUND(l12.avg_ebitda_margin, 1)                         AS avg_ebitda_margin_pct,
    ROUND(l12.avg_rtr, 1)                                   AS avg_rent_to_revenue_pct,
    ROUND(l12.avg_variance, 1)                              AS avg_variance_vs_fcst_pct,
    ROUND(l12.avg_daily_customers, 0)                       AS avg_monthly_customers,
    ROUND(l12.avg_ticket_vnd_k, 0)                         AS avg_ticket_vnd_k,
    -- Latest month snapshot
    ROUND(lm.last_month_rev, 1)                             AS last_month_rev,
    ROUND(lm.last_month_fcst, 1)                            AS last_month_fcst,
    ROUND(lm.last_month_variance, 1)                        AS last_month_variance_pct,
    ROUND(lm.last_month_ebitda, 1)                          AS last_month_ebitda,
    lm.post_opening_month,
    -- Derived flags
    CASE
        WHEN l12.avg_variance > 10   THEN 'Outperformer'
        WHEN l12.avg_variance < -10  THEN 'Underperformer'
        ELSE 'On Track'
    END AS performance_flag,
    CASE
        WHEN l12.avg_rtr > 32 THEN 'High Risk'
        WHEN l12.avg_rtr > 25 THEN 'Watch'
        ELSE 'Healthy'
    END AS rtr_flag,
    -- Payback tracking
    ROUND(s.capex_vnd_m / NULLIF(l12.avg_ebitda_12m, 0), 0) AS implied_payback_months_remaining,
    l12.latest_month
FROM dim_store        s
JOIN latest_12m       l12 ON s.store_id = l12.store_id
JOIN latest_month     lm  ON s.store_id = lm.store_id
WHERE s.status = 'Active';
