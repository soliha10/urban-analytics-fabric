# Integrations

Both integrations run locally on a Gold snapshot exported from Fabric by `07_analytics/09_nb_export_integrations.py`.

```
lh_gold/Files/exports ──download──► 11_integrations/data/
    mobility_air_hourly.csv, daily_city.csv, silver_taxi_sample.parquet, silver_air_quality.parquet
    + yellow_tripdata_2024-01.parquet (raw TLC file, Bronze sample)
```

## Great Expectations + Telegram bot (`great_expectations/`)
```
Telegram /start, /check <dataset> ──► bot.py ──► validate.py ──► GX checkpoint
                                                   ├─► summary + failed expectations in chat
                                                   ├─► reports/<dataset>_report.html
                                                   └─► GX Data Docs
```
- `suites.py`: `taxi_trips` (17 checks) and `air_quality` (12 checks): nulls, ranges, sets, uniqueness,
  distributions (mean, median, quantiles).
- The same `taxi_trips` suite runs on raw Bronze (2024-01-15) and on cleaned Silver:
  Bronze 13/17, Silver 17/17, Air 12/12.

```bash
cd 11_integrations/great_expectations
echo "TELEGRAM_BOT_TOKEN=<token from @BotFather>" > .env
python validate.py
python bot.py
```

## Grafana + TimescaleDB (`grafana/`)
```
Open-Meteo API ─┐
                ├─► weather-job (every N min) ──upsert──► TimescaleDB ──► Grafana
mobility_air ───┘    weather + trips + PM2.5/NO2/O3          weather_enriched (hypertable), job_runs
```
- `job/weather_job.py`: backfills 2024 Q1 hourly weather for the five boroughs, then loads the forecast on every run;
  adds `temp_band`, `wind_band`, `is_raining`, `time_of_day`, `is_weekend`; logs each run to `job_runs`.
- Datasource and dashboard `NYC Weather, Mobility & Air Quality` are provisioned from code.

```bash
cd 11_integrations/grafana
cp .env.example .env
docker compose up -d --build
```
Grafana: http://localhost:3000 (`admin` / `GRAFANA_ADMIN_PASSWORD`).
