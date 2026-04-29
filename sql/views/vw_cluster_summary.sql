-- ============================================================
-- View: vw_cluster_summary
-- Powers the Cluster Planning Power BI report page.
-- ============================================================
CREATE OR REPLACE VIEW vw_cluster_summary AS
WITH cluster_perf AS (
    SELECT
        s.cluster_id,
        COUNT(DISTINCT s.store_id)                   AS active_stores,
        AVG(p.revenue_actual_vnd_m)                  AS avg_monthly_rev,
        SUM(p.revenue_actual_vnd_m)                  AS total_rev_ytd,
        AVG(p.ebitda_margin_pct)                     AS avg_ebitda_margin,
        AVG(p.rent_to_revenue_pct)                   AS avg_rtr,
        AVG(p.variance_pct)                          AS avg_variance,
        SUM(p.customer_count)                        AS total_customers_ytd
    FROM fact_store_performance  p
    JOIN dim_store               s ON p.store_id = s.store_id
    WHERE s.status = 'Active'
      AND p.year_month >= TO_CHAR(DATE_TRUNC('year', CURRENT_DATE), 'YYYY-MM')
    GROUP BY s.cluster_id
),
nso_pipeline AS (
    SELECT
        cluster_id,
        COUNT(*) FILTER (WHERE evaluation_status = 'Approved')      AS approved_sites,
        COUNT(*) FILTER (WHERE evaluation_status = 'Under Review')   AS sites_under_review,
        AVG(revenue_forecast_vnd_m) FILTER
            (WHERE evaluation_status = 'Approved')                   AS avg_approved_fcst_rev
    FROM dim_candidate_site
    GROUP BY cluster_id
)
SELECT
    c.cluster_id,
    c.cluster_name,
    c.tier,
    c.cluster_status,
    c.area_sqkm,
    c.store_target,
    c.lat_center,
    c.lon_center,
    COALESCE(cp.active_stores, 0)                                           AS active_stores,
    GREATEST(c.store_target - COALESCE(cp.active_stores, 0), 0)            AS nso_slots_remaining,
    ROUND(COALESCE(cp.active_stores, 0)::NUMERIC
          / NULLIF(c.store_target, 0) * 100, 1)                            AS market_saturation_pct,
    ROUND(COALESCE(cp.avg_monthly_rev, 0), 1)                              AS avg_monthly_rev_vnd_m,
    ROUND(COALESCE(cp.total_rev_ytd, 0), 0)                               AS total_rev_ytd_vnd_m,
    ROUND(COALESCE(cp.avg_ebitda_margin, 0), 1)                            AS avg_ebitda_margin_pct,
    ROUND(COALESCE(cp.avg_rtr, 0), 1)                                      AS avg_rtr_pct,
    ROUND(COALESCE(cp.avg_variance, 0), 1)                                 AS avg_variance_vs_fcst_pct,
    COALESCE(cp.total_customers_ytd, 0)                                    AS total_customers_ytd,
    COALESCE(np.approved_sites, 0)                                         AS approved_sites_in_pipeline,
    COALESCE(np.sites_under_review, 0)                                     AS sites_under_review,
    ROUND(COALESCE(np.avg_approved_fcst_rev, 0), 1)                        AS avg_approved_site_fcst_rev,
    -- Status label for dashboard slicers
    CASE
        WHEN COALESCE(cp.active_stores,0)::NUMERIC / NULLIF(c.store_target,0) >= 1.0
             THEN 'Saturated'
        WHEN c.cluster_status = 'Watch'
             THEN 'Watch'
        WHEN COALESCE(cp.avg_variance, 0) > 5 AND c.cluster_status = 'Growing'
             THEN 'High Growth'
        ELSE c.cluster_status
    END AS display_status
FROM dim_cluster     c
LEFT JOIN cluster_perf  cp ON c.cluster_id = cp.cluster_id
LEFT JOIN nso_pipeline  np ON c.cluster_id = np.cluster_id;
