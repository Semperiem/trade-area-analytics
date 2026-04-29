-- ============================================================
-- BeanRoute Coffee — Store Performance Fact Table
-- ============================================================

CREATE TABLE fact_store_performance (
    perf_id                  BIGINT       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    store_id                 VARCHAR(10)  NOT NULL REFERENCES dim_store(store_id),
    year_month               VARCHAR(7)   NOT NULL,  -- YYYY-MM
    date_key                 INT          REFERENCES dim_date(date_key),
    post_opening_month       INT          NOT NULL,

    -- Revenue
    revenue_actual_vnd_m     DECIMAL(12,2),
    revenue_forecast_vnd_m   DECIMAL(12,2),
    variance_pct             DECIMAL(8,2)
        GENERATED ALWAYS AS (
            CASE WHEN revenue_forecast_vnd_m <> 0
                 THEN (revenue_actual_vnd_m - revenue_forecast_vnd_m)
                      / revenue_forecast_vnd_m * 100
                 ELSE NULL END
        ) STORED,

    -- Traffic
    customer_count           INT,
    avg_ticket_vnd_k         DECIMAL(10,2),

    -- P&L (VND millions)
    cogs_vnd_m               DECIMAL(12,2),
    gross_profit_vnd_m       DECIMAL(12,2),
    gross_margin_pct         DECIMAL(6,2),
    monthly_rent_vnd_m       DECIMAL(10,2),
    labor_cost_vnd_m         DECIMAL(12,2),
    utilities_vnd_m          DECIMAL(10,2),
    marketing_vnd_m          DECIMAL(10,2),
    other_opex_vnd_m         DECIMAL(10,2),
    ebitda_vnd_m             DECIMAL(12,2),
    ebitda_margin_pct        DECIMAL(6,2),
    rent_to_revenue_pct      DECIMAL(6,2),

    UNIQUE (store_id, year_month)
);

CREATE INDEX idx_perf_store     ON fact_store_performance(store_id);
CREATE INDEX idx_perf_ym        ON fact_store_performance(year_month);
CREATE INDEX idx_perf_date      ON fact_store_performance(date_key);
CREATE INDEX idx_perf_pom       ON fact_store_performance(post_opening_month);

-- Rental profiles reference table
CREATE TABLE ref_rental_profile (
    profile_id                        SERIAL PRIMARY KEY,
    district                          VARCHAR(50),
    cluster_id                        VARCHAR(10),
    tier                              VARCHAR(20),
    store_type                        VARCHAR(20),
    avg_rent_vnd_m                    DECIMAL(10,2),
    min_rent_vnd_m                    DECIMAL(10,2),
    max_rent_vnd_m                    DECIMAL(10,2),
    avg_rent_per_sqm_vnd_k            DECIMAL(10,2),
    typical_lease_term_years          INT,
    avg_annual_rent_increase_pct      DECIMAL(6,2),
    target_rent_to_revenue_pct_good   DECIMAL(6,2),
    target_rent_to_revenue_pct_max    DECIMAL(6,2)
);
