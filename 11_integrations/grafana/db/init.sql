CREATE EXTENSION IF NOT EXISTS timescaledb;

CREATE TABLE weather_enriched
(
    time                    TIMESTAMPTZ       NOT NULL,
    borough                 TEXT              NOT NULL,
    temperature_c           DOUBLE PRECISION,
    apparent_temperature_c  DOUBLE PRECISION,
    humidity_pct            DOUBLE PRECISION,
    precipitation_mm        DOUBLE PRECISION,
    wind_speed_kmh          DOUBLE PRECISION,
    wind_direction_deg      DOUBLE PRECISION,
    temp_band               TEXT,
    wind_band               TEXT,
    is_raining              BOOLEAN,
    time_of_day             TEXT,
    is_weekend              BOOLEAN,
    trip_count              BIGINT,
    revenue_usd             DOUBLE PRECISION,
    pm25                    DOUBLE PRECISION,
    no2                     DOUBLE PRECISION,
    o3                      DOUBLE PRECISION,
    source                  TEXT              NOT NULL,
    loaded_at               TIMESTAMPTZ       NOT NULL DEFAULT now(),
    PRIMARY KEY (time, borough)
);

SELECT create_hypertable('weather_enriched', 'time');

CREATE TABLE job_runs
(
    run_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    mode           TEXT         NOT NULL,
    rows_upserted  INT          NOT NULL,
    status         TEXT         NOT NULL
);
