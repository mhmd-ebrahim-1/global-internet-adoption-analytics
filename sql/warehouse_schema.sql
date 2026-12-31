-- Star-schema analytical warehouse for World Bank IT.NET.USER.ZS (2000-2024 & 2030 Forecast)

DROP VIEW IF EXISTS vw_yoy_changes;
DROP VIEW IF EXISTS vw_regional_annual;
DROP VIEW IF EXISTS vw_latest_by_country;

DROP TABLE IF EXISTS fact_anomalies;
DROP TABLE IF EXISTS fact_forecasts_2030;
DROP TABLE IF EXISTS fact_internet_adoption;
DROP TABLE IF EXISTS dim_year;
DROP TABLE IF EXISTS dim_country;

CREATE TABLE dim_country (
    country_code TEXT PRIMARY KEY,
    country TEXT NOT NULL,
    country_short TEXT NOT NULL,
    region TEXT NOT NULL,
    is_arab_world INTEGER NOT NULL CHECK (is_arab_world IN (0, 1)),
    arab_world_label TEXT NOT NULL,
    arab_subregion TEXT NOT NULL,
    balanced_panel INTEGER NOT NULL CHECK (balanced_panel IN (0, 1)),
    first_year INTEGER NOT NULL,
    latest_year INTEGER NOT NULL,
    years_reported INTEGER NOT NULL,
    missing_years_count INTEGER NOT NULL,
    completeness_pct REAL NOT NULL,
    baseline_2000_pct REAL,
    val_2010_pct REAL,
    val_2017_pct REAL,
    val_2019_pct REAL,
    val_2021_pct REAL,
    latest_pct REAL NOT NULL,
    total_gain_pp REAL,
    covid_velocity_pp_yr REAL,
    pre_covid_velocity_pp_yr REAL,
    adoption_tier_latest TEXT NOT NULL,
    archetype TEXT,
    forecast_2030_pct REAL,
    forecast_model TEXT,
    forecast_r2 REAL
);

CREATE TABLE dim_year (
    year INTEGER PRIMARY KEY,
    date_key TEXT NOT NULL,
    decade TEXT NOT NULL,
    era TEXT NOT NULL,
    is_forecast_year INTEGER NOT NULL CHECK (is_forecast_year IN (0, 1)),
    period_type TEXT NOT NULL
);

CREATE TABLE fact_internet_adoption (
    country_code TEXT NOT NULL,
    year INTEGER NOT NULL,
    internet_users_pct REAL NOT NULL CHECK (internet_users_pct >= 0 AND internet_users_pct <= 100),
    yoy_change_pp REAL,
    rolling_3yr_mean REAL,
    adoption_tier TEXT NOT NULL,
    PRIMARY KEY (country_code, year),
    FOREIGN KEY (country_code) REFERENCES dim_country (country_code),
    FOREIGN KEY (year) REFERENCES dim_year (year)
);

CREATE TABLE fact_forecasts_2030 (
    country_code TEXT NOT NULL,
    year INTEGER NOT NULL,
    forecast_pct REAL NOT NULL CHECK (forecast_pct >= 0 AND forecast_pct <= 100),
    lower_90_pct REAL NOT NULL CHECK (lower_90_pct >= 0 AND lower_90_pct <= 100),
    upper_90_pct REAL NOT NULL CHECK (upper_90_pct >= 0 AND upper_90_pct <= 100),
    model_used TEXT NOT NULL,
    PRIMARY KEY (country_code, year),
    FOREIGN KEY (country_code) REFERENCES dim_country (country_code),
    FOREIGN KEY (year) REFERENCES dim_year (year)
);

CREATE TABLE fact_anomalies (
    country_code TEXT NOT NULL,
    year INTEGER NOT NULL,
    prev_pct REAL NOT NULL,
    curr_pct REAL NOT NULL,
    yoy_change_pp REAL NOT NULL,
    anomaly_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    PRIMARY KEY (country_code, year, anomaly_type),
    FOREIGN KEY (country_code) REFERENCES dim_country (country_code),
    FOREIGN KEY (year) REFERENCES dim_year (year)
);

CREATE INDEX idx_fact_adoption_year ON fact_internet_adoption (year);
CREATE INDEX idx_dim_country_region ON dim_country (region);
CREATE INDEX idx_fact_forecasts_year ON fact_forecasts_2030 (year);

CREATE VIEW vw_latest_by_country AS
WITH ranked AS (
    SELECT
        f.country_code,
        c.country,
        c.country_short,
        c.region,
        c.is_arab_world,
        c.arab_subregion,
        c.balanced_panel,
        f.year AS latest_year,
        f.internet_users_pct AS latest_pct,
        f.adoption_tier AS latest_tier,
        ROW_NUMBER() OVER (PARTITION BY f.country_code ORDER BY f.year DESC) AS rn
    FROM fact_internet_adoption f
    JOIN dim_country c ON f.country_code = c.country_code
)
SELECT
    country_code, country, country_short, region, is_arab_world,
    arab_subregion, balanced_panel, latest_year, latest_pct, latest_tier
FROM ranked
WHERE rn = 1;

CREATE VIEW vw_regional_annual AS
SELECT
    c.region,
    f.year,
    COUNT(*) AS n_countries,
    ROUND(AVG(f.internet_users_pct), 2) AS mean_pct,
    ROUND(MIN(f.internet_users_pct), 2) AS min_pct,
    ROUND(MAX(f.internet_users_pct), 2) AS max_pct,
    ROUND(AVG(CASE WHEN c.balanced_panel = 1 THEN f.internet_users_pct END), 2) AS balanced_mean_pct
FROM fact_internet_adoption f
JOIN dim_country c ON f.country_code = c.country_code
GROUP BY c.region, f.year;

CREATE VIEW vw_yoy_changes AS
SELECT
    f.country_code,
    c.country,
    c.region,
    f.year,
    f.internet_users_pct AS curr_pct,
    LAG(f.year) OVER (PARTITION BY f.country_code ORDER BY f.year) AS prev_year,
    LAG(f.internet_users_pct) OVER (PARTITION BY f.country_code ORDER BY f.year) AS prev_pct,
    CASE
        WHEN f.year - LAG(f.year) OVER (PARTITION BY f.country_code ORDER BY f.year) = 1
        THEN ROUND(f.internet_users_pct - LAG(f.internet_users_pct) OVER (PARTITION BY f.country_code ORDER BY f.year), 4)
        ELSE NULL
    END AS yoy_pp
FROM fact_internet_adoption f
JOIN dim_country c ON f.country_code = c.country_code;
