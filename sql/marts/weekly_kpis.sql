-- Reference SQL (used for documentation and parity checks)
-- Weekly KPI mart from fact_energy_observations
-- Note: main pipeline computes KPIs in Python for portability.

WITH weekly AS (
  SELECT
    date_trunc('week', observation_date)::date AS week_start,
    series_id,
    product_id,
    region_id,
    AVG(value) AS avg_value
  FROM fact_energy_observations
  GROUP BY 1,2,3,4
),
lagged AS (
  SELECT
    *,
    avg_value - LAG(avg_value) OVER (PARTITION BY series_id ORDER BY week_start) AS wow_change,
    AVG(avg_value) OVER (PARTITION BY series_id ORDER BY week_start ROWS BETWEEN 3 PRECEDING AND CURRENT ROW) AS rolling_4w_avg,
    STDDEV_POP(avg_value) OVER (PARTITION BY series_id ORDER BY week_start ROWS BETWEEN 3 PRECEDING AND CURRENT ROW) AS rolling_4w_volatility
  FROM weekly
)
SELECT * FROM lagged;
