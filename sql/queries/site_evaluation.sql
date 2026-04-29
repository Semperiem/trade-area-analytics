-- ============================================================
-- Candidate Site Evaluation Queries
-- Usage: site pipeline review; NSO shortlisting
-- ============================================================

-- 1. Full site pipeline with latest evaluation score
SELECT
    cs.site_id,
    cs.site_name,
    cs.district,
    cs.cluster_id,
    cs.tier,
    cs.proposed_store_type,
    cs.proposed_size_sqm,
    cs.proposed_monthly_rent_vnd_m,
    cs.foot_traffic_index,
    cs.visibility_score,
    cs.accessibility_score,
    cs.nearby_competitors_500m,
    cs.own_stores_within_1km,
    cs.population_1km,
    cs.revenue_forecast_vnd_m,
    cs.projected_rent_to_revenue_pct,
    cs.capex_estimate_vnd_m,
    cs.payback_months_estimate,
    cs.evaluation_status,
    ev.composite_score,
    ev.recommendation,
    ev.rank_vs_pipeline,
    ev.eval_date
FROM dim_candidate_site cs
LEFT JOIN LATERAL (
    SELECT composite_score, recommendation, rank_vs_pipeline, eval_date
    FROM   fact_site_evaluation
    WHERE  site_id = cs.site_id
    ORDER  BY eval_date DESC
    LIMIT  1
) ev ON TRUE
WHERE cs.evaluation_status <> 'Rejected'
ORDER BY ev.composite_score DESC NULLS LAST;


-- 2. Sites in priority clusters with payback under 36 months
SELECT
    cs.site_id,
    cs.site_name,
    cs.district,
    c.cluster_name,
    c.cluster_status,
    cs.proposed_store_type,
    cs.revenue_forecast_vnd_m,
    cs.capex_estimate_vnd_m,
    cs.payback_months_estimate,
    ROUND(cs.revenue_forecast_vnd_m * 0.18, 1)           AS est_monthly_ebitda,   -- 18% margin
    cs.projected_rent_to_revenue_pct,
    cs.foot_traffic_index,
    cs.evaluation_status
FROM dim_candidate_site cs
JOIN dim_cluster        c  ON cs.cluster_id = c.cluster_id
WHERE c.cluster_status IN ('Growing')
  AND cs.payback_months_estimate <= 36
  AND cs.evaluation_status       <> 'Rejected'
  AND cs.projected_rent_to_revenue_pct < 32
ORDER BY cs.payback_months_estimate;


-- 3. Analog store matching — find best comps for a candidate site
WITH site_attrs AS (
    SELECT *
    FROM   dim_candidate_site
    WHERE  site_id = :site_id
),
store_distances AS (
    SELECT
        s.store_id,
        s.store_name,
        s.cluster_tier,
        s.store_type,
        s.district,
        s.size_sqm,
        s.visibility_score,
        s.accessibility_score,
        s.nearby_competitors_500m,
        -- Euclidean distance across key features (simplified)
        SQRT(
            POWER(s.visibility_score     - sa.visibility_score, 2)      * 3 +
            POWER(s.accessibility_score  - sa.accessibility_score, 2)   * 2 +
            POWER((s.size_sqm - sa.proposed_size_sqm) / 20.0, 2)        * 2 +
            POWER(s.nearby_competitors_500m - sa.nearby_competitors_500m, 2)
        )                                                               AS feature_distance,
        rev.avg_mature_rev
    FROM   dim_store s
    CROSS  JOIN site_attrs sa
    LEFT JOIN (
        SELECT store_id, ROUND(AVG(revenue_actual_vnd_m), 1) AS avg_mature_rev
        FROM   fact_store_performance
        WHERE  post_opening_month >= 18
        GROUP  BY store_id
    ) rev ON s.store_id = rev.store_id
    WHERE s.status      = 'Active'
      AND s.store_type  = (SELECT proposed_store_type FROM site_attrs)
      AND s.cluster_tier= (SELECT tier               FROM site_attrs)
)
SELECT
    store_id, store_name, cluster_tier, store_type, district,
    size_sqm, visibility_score, accessibility_score,
    nearby_competitors_500m,
    ROUND(feature_distance, 3)  AS feature_distance,
    avg_mature_rev,
    RANK() OVER (ORDER BY feature_distance) AS analog_rank
FROM   store_distances
WHERE  avg_mature_rev IS NOT NULL
ORDER  BY feature_distance
LIMIT  5;
