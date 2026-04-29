-- ============================================================
-- BeanRoute Coffee — Store Master Schema
-- Compatible with: PostgreSQL / BigQuery / SQL Server
-- ============================================================

CREATE TABLE dim_cluster (
    cluster_id      VARCHAR(10)  PRIMARY KEY,
    cluster_name    VARCHAR(50)  NOT NULL,
    tier            VARCHAR(20)  NOT NULL CHECK (tier IN ('Premium','Mid','Economy')),
    lat_center      DECIMAL(9,6),
    lon_center      DECIMAL(9,6),
    area_sqkm       DECIMAL(8,2),
    store_target    INT,
    cluster_status  VARCHAR(20)  CHECK (cluster_status IN ('Growing','Stable','Saturated','Watch'))
);

CREATE TABLE dim_store (
    store_id                VARCHAR(10)  PRIMARY KEY,
    store_name              VARCHAR(100) NOT NULL,
    district                VARCHAR(50)  NOT NULL,
    cluster_id              VARCHAR(10)  REFERENCES dim_cluster(cluster_id),
    cluster_name            VARCHAR(50),
    cluster_tier            VARCHAR(20),
    store_type              VARCHAR(20)  NOT NULL CHECK (store_type IN ('Kiosk','Standard','Flagship')),
    floor_level             INT          DEFAULT 1,
    size_sqm                INT,
    latitude                DECIMAL(9,6),
    longitude               DECIMAL(9,6),
    opening_date            DATE         NOT NULL,
    close_date              DATE,
    status                  VARCHAR(20)  NOT NULL CHECK (status IN ('Active','Closed','Relocated')),
    monthly_rent_vnd_m      DECIMAL(10,2),  -- VND millions
    capex_vnd_m             DECIMAL(10,2),  -- VND millions
    visibility_score        INT          CHECK (visibility_score BETWEEN 1 AND 5),
    accessibility_score     INT          CHECK (accessibility_score BETWEEN 1 AND 5),
    nearby_competitors_500m INT,
    own_stores_within_1km   INT,
    lease_term_years        INT,
    next_renewal_date       DATE
);

-- Date dimension (generate via stored procedure or ETL)
CREATE TABLE dim_date (
    date_key        INT          PRIMARY KEY,  -- YYYYMMDD
    full_date       DATE         NOT NULL,
    year            INT          NOT NULL,
    quarter         INT          NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month_num       INT          NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name      VARCHAR(12)  NOT NULL,
    year_month      VARCHAR(7)   NOT NULL,  -- YYYY-MM
    is_rainy_season BOOLEAN,                -- May–Oct in HCMC
    fiscal_week     INT
);

-- Indexes
CREATE INDEX idx_store_cluster ON dim_store(cluster_id);
CREATE INDEX idx_store_status  ON dim_store(status);
CREATE INDEX idx_store_opening ON dim_store(opening_date);
