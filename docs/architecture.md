# Architecture

## Pipeline Flow
1. **Extract**: EIA series IDs defined in `config/eia_series.yml` are fetched via the EIA API (or sample data if enabled).
2. **Validate**: Basic checks for missing values, duplicates, and invalid dates.
3. **Load**: Dimensional model with `dim_region`, `dim_product`, and `fact_energy_observations`.
4. **KPI Mart**: Weekly KPIs computed from facts.
5. **ML**: IsolationForest anomaly scoring and trend-based forecasting.
6. **Visualize**: Chart images written to `output/charts/`.
7. **Export**: Excel workbook with executive summary, KPI tables, anomalies, forecast, and embedded charts.

## Data Model
- `dim_region`: region metadata
- `dim_product`: product/fuel metadata
- `fact_energy_observations`: normalized time series
- `mart_weekly_ops_kpis`: weekly KPIs
- `mart_anomalies`: anomaly flags and scores
- `mart_forecasts`: next-week summary
- `etl_run_log`: run metadata

## Output Artifacts
- `output/extracted_observations.csv`
- `output/charts/*.png`
- `output/energy_ops_weekly_report.xlsx`

## Manual PivotTable (1-minute setup)
1. Open `output/energy_ops_weekly_report.xlsx`.
2. Go to the `Pivot_Source` sheet.
3. Insert → PivotTable → New Worksheet.
4. Drag `product_code` to Rows, `week_start` to Columns, and `avg_value` to Values.
5. Add `region_code` as a Filter.

This keeps the report portable across OS/Excel versions while still enabling quick drilldowns.
