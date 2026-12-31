-- Ten production SQL analytical queries for World Bank IT.NET.USER.ZS

-- Q1: global_annual_trend
SELECT
    f.year,
    COUNT(*) AS n_all,
    ROUND(AVG(f.internet_users_pct), 2) AS mean_all_pct,
    SUM(CASE WHEN c.balanced_panel = 1 THEN 1 ELSE 0 END) AS n_balanced,
    ROUND(AVG(CASE WHEN c.balanced_panel = 1 THEN f.internet_users_pct END), 2) AS mean_balanced_pct,
    ROUND(MIN(f.internet_users_pct), 2) AS min_pct,
    ROUND(MAX(f.internet_users_pct), 2) AS max_pct
FROM fact_internet_adoption f
JOIN dim_country c ON f.country_code = c.country_code
GROUP BY f.year
ORDER BY f.year;

-- Q2: regional_snapshot_2024
SELECT
    r.region,
    r.n_countries,
    r.mean_pct AS mean_2024_pct,
    ROUND(r.mean_pct - r2000.mean_pct, 2) AS gain_2000_2024_pp,
    r.min_pct,
    r.max_pct,
    RANK() OVER (ORDER BY r.mean_pct DESC) AS region_rank
FROM vw_regional_annual r
LEFT JOIN vw_regional_annual r2000 ON r.region = r2000.region AND r2000.year = 2000
WHERE r.year = 2024
ORDER BY r.mean_pct DESC;

-- Q3: top_and_bottom_15_latest
WITH ranked AS (
    SELECT
        country_code, country_short, region, latest_year, ROUND(latest_pct, 2) AS latest_pct,
        RANK() OVER (ORDER BY latest_pct DESC) AS top_rank,
        RANK() OVER (ORDER BY latest_pct ASC) AS bottom_rank
    FROM vw_latest_by_country
)
SELECT 'TOP_15' AS group_type, country_code, country_short, region, latest_year, latest_pct, top_rank AS rank_num
FROM ranked WHERE top_rank <= 15
UNION ALL
SELECT 'BOTTOM_15' AS group_type, country_code, country_short, region, latest_year, latest_pct, bottom_rank AS rank_num
FROM ranked WHERE bottom_rank <= 15
ORDER BY group_type DESC, rank_num ASC;

-- Q4: fastest_25yr_improvers
WITH y2000 AS (
    SELECT country_code, internet_users_pct AS pct_2000
    FROM fact_internet_adoption WHERE year = 2000
),
y2024 AS (
    SELECT country_code, internet_users_pct AS pct_2024
    FROM fact_internet_adoption WHERE year = 2024
)
SELECT
    c.country_code,
    c.country_short,
    c.region,
    ROUND(y2000.pct_2000, 2) AS pct_2000,
    ROUND(y2024.pct_2024, 2) AS pct_2024,
    ROUND(y2024.pct_2024 - y2000.pct_2000, 2) AS gain_pp,
    ROUND((POWER(CASE WHEN y2000.pct_2000 > 0.01 THEN y2024.pct_2024 / y2000.pct_2000 ELSE NULL END, 1.0/24.0) - 1) * 100, 2) AS implied_cagr_pct,
    RANK() OVER (ORDER BY (y2024.pct_2024 - y2000.pct_2000) DESC) AS gain_rank
FROM dim_country c
JOIN y2000 ON c.country_code = y2000.country_code
JOIN y2024 ON c.country_code = y2024.country_code
ORDER BY gain_pp DESC
LIMIT 20;

-- Q5: covid_acceleration_ranking
WITH pivot_yrs AS (
    SELECT
        country_code,
        MAX(CASE WHEN year = 2017 THEN internet_users_pct END) AS v2017,
        MAX(CASE WHEN year = 2019 THEN internet_users_pct END) AS v2019,
        MAX(CASE WHEN year = 2021 THEN internet_users_pct END) AS v2021
    FROM fact_internet_adoption
    WHERE year IN (2017, 2019, 2021)
    GROUP BY country_code
)
SELECT
    c.country_code,
    c.country_short,
    c.region,
    ROUND((p.v2019 - p.v2017) / 2.0, 2) AS pre_covid_pp_yr,
    ROUND((p.v2021 - p.v2019) / 2.0, 2) AS covid_pp_yr,
    ROUND(((p.v2021 - p.v2019) / 2.0) - ((p.v2019 - p.v2017) / 2.0), 2) AS acceleration_pp_yr
FROM pivot_yrs p
JOIN dim_country c ON p.country_code = c.country_code
WHERE p.v2017 IS NOT NULL AND p.v2019 IS NOT NULL AND p.v2021 IS NOT NULL
ORDER BY acceleration_pp_yr DESC
LIMIT 20;

-- Q6: digital_divide_quartiles_by_decade
WITH q AS (
    SELECT
        year,
        internet_users_pct,
        NTILE(4) OVER (PARTITION BY year ORDER BY internet_users_pct) AS quartile
    FROM fact_internet_adoption
    WHERE year IN (2000, 2010, 2019, 2024)
)
SELECT
    year,
    quartile,
    COUNT(*) AS n_countries,
    ROUND(MIN(internet_users_pct), 2) AS min_pct,
    ROUND(AVG(internet_users_pct), 2) AS mean_pct,
    ROUND(MAX(internet_users_pct), 2) AS max_pct
FROM q
GROUP BY year, quartile
ORDER BY year, quartile;

-- Q7: arab_world_leaderboard
WITH global_latest AS (
    SELECT AVG(latest_pct) AS global_mean FROM vw_latest_by_country
)
SELECT
    l.country_code,
    l.country_short,
    l.arab_subregion,
    l.latest_year,
    ROUND(l.latest_pct, 2) AS latest_pct,
    ROUND(l.latest_pct - g.global_mean, 2) AS vs_global_mean_pp,
    RANK() OVER (ORDER BY l.latest_pct DESC) AS arab_rank
FROM vw_latest_by_country l
CROSS JOIN global_latest g
WHERE l.is_arab_world = 1
ORDER BY l.latest_pct DESC;

-- Q8: adoption_tier_migration_2000_to_latest
WITH y2000 AS (
    SELECT country_code, adoption_tier AS tier_2000
    FROM fact_internet_adoption WHERE year = 2000
)
SELECT
    y2000.tier_2000,
    l.latest_tier,
    COUNT(*) AS n_countries
FROM y2000
JOIN vw_latest_by_country l ON y2000.country_code = l.country_code
GROUP BY y2000.tier_2000, l.latest_tier
ORDER BY y2000.tier_2000, l.latest_tier;

-- Q9: largest_yoy_shocks_and_jumps
SELECT
    country_code,
    country,
    region,
    year,
    ROUND(prev_pct, 2) AS prev_pct,
    ROUND(curr_pct, 2) AS curr_pct,
    ROUND(yoy_pp, 2) AS yoy_pp,
    CASE WHEN yoy_pp <= -5 THEN 'DROP' ELSE 'JUMP' END AS shock_type
FROM vw_yoy_changes
WHERE yoy_pp IS NOT NULL AND (yoy_pp <= -5.0 OR yoy_pp >= 15.0)
ORDER BY ABS(yoy_pp) DESC
LIMIT 25;

-- Q10: data_completeness_audit
SELECT
    country_code,
    country_short,
    region,
    first_year,
    latest_year,
    years_reported,
    missing_years_count,
    completeness_pct,
    balanced_panel
FROM dim_country
WHERE years_reported < 25 OR latest_year < 2024
ORDER BY years_reported ASC, latest_year ASC, country_short ASC
LIMIT 40;
