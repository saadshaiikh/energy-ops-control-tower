CREATE TABLE IF NOT EXISTS dim_region (
  region_id SERIAL PRIMARY KEY,
  region_code TEXT UNIQUE NOT NULL,
  region_name TEXT NOT NULL,
  grouping TEXT
);

CREATE TABLE IF NOT EXISTS dim_product (
  product_id SERIAL PRIMARY KEY,
  product_code TEXT UNIQUE NOT NULL,
  product_name TEXT NOT NULL,
  category TEXT
);

CREATE TABLE IF NOT EXISTS raw_eia_payloads (
  payload_id BIGSERIAL PRIMARY KEY,
  series_id TEXT NOT NULL,
  payload JSONB NOT NULL,
  fetched_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fact_energy_observations (
  observation_id BIGSERIAL PRIMARY KEY,
  series_id TEXT NOT NULL,
  product_id INTEGER REFERENCES dim_product(product_id),
  region_id INTEGER REFERENCES dim_region(region_id),
  observation_date DATE NOT NULL,
  value NUMERIC NOT NULL,
  unit TEXT,
  frequency TEXT,
  source TEXT DEFAULT 'EIA',
  inserted_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_fact_series_date ON fact_energy_observations(series_id, observation_date);

CREATE TABLE IF NOT EXISTS mart_weekly_ops_kpis (
  kpi_id BIGSERIAL PRIMARY KEY,
  week_start DATE NOT NULL,
  series_id TEXT NOT NULL,
  product_id INTEGER REFERENCES dim_product(product_id),
  region_id INTEGER REFERENCES dim_region(region_id),
  avg_value NUMERIC,
  wow_change NUMERIC,
  rolling_4w_avg NUMERIC,
  rolling_4w_volatility NUMERIC,
  trend_direction TEXT,
  inventory_build_draw NUMERIC,
  utilization_trend NUMERIC,
  stale_flag BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mart_anomalies (
  anomaly_id BIGSERIAL PRIMARY KEY,
  week_start DATE NOT NULL,
  series_id TEXT NOT NULL,
  product_id INTEGER REFERENCES dim_product(product_id),
  region_id INTEGER REFERENCES dim_region(region_id),
  value NUMERIC,
  anomaly_score NUMERIC,
  is_anomaly BOOLEAN,
  reason_code TEXT,
  explanation TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mart_forecasts (
  forecast_id BIGSERIAL PRIMARY KEY,
  week_start DATE NOT NULL,
  series_id TEXT NOT NULL,
  product_id INTEGER REFERENCES dim_product(product_id),
  region_id INTEGER REFERENCES dim_region(region_id),
  forecast_value NUMERIC,
  lower_bound NUMERIC,
  upper_bound NUMERIC,
  method TEXT,
  note TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS etl_run_log (
  run_id BIGSERIAL PRIMARY KEY,
  run_ts TIMESTAMP NOT NULL DEFAULT NOW(),
  step TEXT NOT NULL,
  status TEXT NOT NULL,
  row_count INTEGER,
  message TEXT
);
