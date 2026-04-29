-- ============================================================
-- BeanRoute Coffee — Candidate Site & Competitor Schema
-- ============================================================

CREATE TABLE dim_candidate_site (
    site_id                        VARCHAR(10)  PRIMARY KEY,
    site_name                      VARCHAR(100) NOT NULL,
    district                       VARCHAR(50),
    cluster_id                     VARCHAR(10)  REFERENCES dim_cluster(cluster_id),
    tier                           VARCHAR(20),
    proposed_store_type            VARCHAR(20)  CHECK (proposed_store_type IN ('Kiosk','Standard','Flagship')),
    proposed_size_sqm              INT,
    latitude                       DECIMAL(9,6),
    longitude                      DECIMAL(9,6),
    proposed_monthly_rent_vnd_m    DECIMAL(10,2),
    visibility_score               INT          CHECK (visibility_score BETWEEN 1 AND 5),
    accessibility_score            INT          CHECK (accessibility_score BETWEEN 1 AND 5),
    foot_traffic_index             INT          CHECK (foot_traffic_index BETWEEN 0 AND 100),
    nearby_competitors_500m        INT,
    own_stores_within_1km          INT,
    population_500m                INT,
    population_1km                 INT,
    revenue_forecast_vnd_m         DECIMAL(10,2),
    projected_rent_to_revenue_pct  DECIMAL(6,2),
    capex_estimate_vnd_m           DECIMAL(10,2),
    payback_months_estimate        INT,
    evaluation_status              VARCHAR(20)  CHECK (evaluation_status IN ('Under Review','Approved','Rejected')),
    created_at                     TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    updated_at                     TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE fact_site_evaluation (
    eval_id                 SERIAL PRIMARY KEY,
    site_id                 VARCHAR(10) REFERENCES dim_candidate_site(site_id),
    eval_date               DATE        NOT NULL,
    evaluator               VARCHAR(100),

    -- Scoring components (0–1 normalised)
    s_foot_traffic          DECIMAL(6,4),
    s_visibility            DECIMAL(6,4),
    s_accessibility         DECIMAL(6,4),
    s_population            DECIMAL(6,4),
    s_competition_risk      DECIMAL(6,4),
    s_rent_efficiency       DECIMAL(6,4),
    s_own_network_risk      DECIMAL(6,4),

    -- Composite
    composite_score         DECIMAL(6,2),
    recommendation          VARCHAR(30),
    rank_vs_pipeline        INT,
    notes                   TEXT
);

CREATE TABLE dim_competitor (
    competitor_id                VARCHAR(15)  PRIMARY KEY,
    brand                        VARCHAR(100) NOT NULL,
    district                     VARCHAR(50),
    pricing_tier                 VARCHAR(20)  CHECK (pricing_tier IN ('Premium','Mid','Economy')),
    latitude                     DECIMAL(9,6),
    longitude                    DECIMAL(9,6),
    estimated_daily_customers    INT,
    estimated_monthly_rev_vnd_m  DECIMAL(10,2)
);

CREATE INDEX idx_site_cluster  ON dim_candidate_site(cluster_id);
CREATE INDEX idx_site_status   ON dim_candidate_site(evaluation_status);
CREATE INDEX idx_comp_district ON dim_competitor(district);
CREATE INDEX idx_comp_brand    ON dim_competitor(brand);
