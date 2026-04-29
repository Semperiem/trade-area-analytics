-- ============================================================
-- Rental Profile Benchmarking Queries
-- Usage: contract renewal prep; new site rent assessment
-- ============================================================

-- 1. Rent-to-revenue ratio vs benchmark by district and store type
SELECT
    s.district,
    s.cluster_id,
    s.cluster_tier,
    s.store_type,
    s.store_name,
    s.monthly_rent_vnd_m                                    AS current_rent_vnd_m,
    ROUND(AVG(p.revenue_actual_vnd_m), 1)                   AS avg_actual_rev_vnd_m,
    ROUND(s.monthly_rent_vnd_m
          / NULLIF(AVG(p.revenue_actual_vnd_m), 0) * 100, 1) AS actual_rtr_pct,
    rp.avg_rent_vnd_m                                       AS benchmark_avg_rent,
    rp.target_rent_to_revenue_pct_good                      AS benchmark_good_rtr,
    rp.target_rent_to_revenue_pct_max                       AS benchmark_max_rtr,
    CASE
        WHEN s.monthly_rent_vnd_m / NULLIF(AVG(p.revenue_actual_vnd_m),0) * 100
             > rp.target_rent_to_revenue_pct_max   THEN 'High Risk — Renegotiate'
        WHEN s.monthly_rent_vnd_m / NULLIF(AVG(p.revenue_actual_vnd_m),0) * 100
             > rp.target_rent_to_revenue_pct_good  THEN 'Watch'
        ELSE 'Healthy'
    END AS rtr_status
FROM dim_store               s
JOIN fact_store_performance  p  ON s.store_id = p.store_id
LEFT JOIN ref_rental_profile rp ON s.district = rp.district
                                AND s.store_type = rp.store_type
WHERE s.status = 'Active'
  AND p.year_month BETWEEN '2024-07' AND '2024-12'   -- last 6 months
GROUP BY s.store_id, s.store_name, s.district, s.cluster_id, s.cluster_tier,
         s.store_type, s.monthly_rent_vnd_m,
         rp.avg_rent_vnd_m, rp.target_rent_to_revenue_pct_good,
         rp.target_rent_to_revenue_pct_max
ORDER BY actual_rtr_pct DESC;


-- 2. Stores due for renewal in next 18 months with risk flags
SELECT
    s.store_id,
    s.store_name,
    s.district,
    s.cluster_id,
    s.store_type,
    s.next_renewal_date,
    s.monthly_rent_vnd_m                                         AS current_rent,
    ROUND(s.monthly_rent_vnd_m
          * (1 + rp.avg_annual_rent_increase_pct / 100)
          ^ s.lease_term_years, 1)                               AS projected_rent_at_renewal,
    rp.avg_annual_rent_increase_pct                              AS expected_increase_pct_pa,
    recent.avg_rev_6m,
    ROUND(s.monthly_rent_vnd_m / NULLIF(recent.avg_rev_6m,0)*100, 1) AS current_rtr_pct,
    ROUND(
        (s.monthly_rent_vnd_m * (1+rp.avg_annual_rent_increase_pct/100)^s.lease_term_years)
        / NULLIF(recent.avg_rev_6m * 1.05, 0) * 100, 1         -- assume 5% revenue growth
    )                                                            AS projected_rtr_at_renewal,
    rp.target_rent_to_revenue_pct_max                           AS max_benchmark_rtr,
    CASE
        WHEN s.monthly_rent_vnd_m / NULLIF(recent.avg_rev_6m,0)*100
             > rp.target_rent_to_revenue_pct_max  THEN 'Critical — Renegotiate or Exit'
        WHEN s.monthly_rent_vnd_m / NULLIF(recent.avg_rev_6m,0)*100
             > rp.target_rent_to_revenue_pct_good THEN 'Negotiate Hard'
        ELSE 'Standard Renewal'
    END AS renewal_recommendation
FROM dim_store s
LEFT JOIN ref_rental_profile rp
       ON s.district = rp.district AND s.store_type = rp.store_type
LEFT JOIN (
    SELECT store_id, ROUND(AVG(revenue_actual_vnd_m), 1) AS avg_rev_6m
    FROM   fact_store_performance
    WHERE  year_month BETWEEN '2024-07' AND '2024-12'
    GROUP  BY store_id
) recent ON s.store_id = recent.store_id
WHERE s.status = 'Active'
  AND s.next_renewal_date BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '18 months'
ORDER BY s.next_renewal_date;


-- 3. District-level rent market summary
SELECT
    rp.district,
    rp.cluster_id,
    rp.tier,
    rp.store_type,
    rp.min_rent_vnd_m,
    rp.avg_rent_vnd_m,
    rp.max_rent_vnd_m,
    rp.avg_rent_per_sqm_vnd_k,
    rp.typical_lease_term_years,
    rp.avg_annual_rent_increase_pct,
    COUNT(s.store_id)                                       AS beanroute_stores_in_district,
    ROUND(AVG(s.monthly_rent_vnd_m), 1)                    AS beanroute_avg_actual_rent
FROM ref_rental_profile rp
LEFT JOIN dim_store s ON s.district = rp.district
                      AND s.store_type = rp.store_type
                      AND s.status = 'Active'
GROUP BY rp.district, rp.cluster_id, rp.tier, rp.store_type,
         rp.min_rent_vnd_m, rp.avg_rent_vnd_m, rp.max_rent_vnd_m,
         rp.avg_rent_per_sqm_vnd_k, rp.typical_lease_term_years,
         rp.avg_annual_rent_increase_pct
ORDER BY rp.district, rp.store_type;
