import os
import time
from datetime import datetime

import pandas as pd
import psycopg
import requests

DATABASE_URL = os.environ["DATABASE_URL"]
MOBILITY_FILE = os.environ.get("MOBILITY_FILE", "/data/mobility_air_hourly.csv")
INTERVAL_MINUTES = int(os.environ.get("JOB_INTERVAL_MINUTES", "60"))
BACKFILL_WINDOW = {"start_date": os.environ.get("BACKFILL_START", "2024-01-01"), "end_date": os.environ.get("BACKFILL_END", "2024-03-31")}
RECENT_WINDOW = {"past_days": 2, "forecast_days": 1}
LOCAL_TIMEZONE = "America/New_York"

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

HOURLY_FIELDS = {
    "temperature_2m": "temperature_c",
    "apparent_temperature": "apparent_temperature_c",
    "relative_humidity_2m": "humidity_pct",
    "precipitation": "precipitation_mm",
    "wind_speed_10m": "wind_speed_kmh",
    "wind_direction_10m": "wind_direction_deg",
}

BOROUGH_CENTROIDS = {
    "Manhattan": (40.7831, -73.9712),
    "Brooklyn": (40.6782, -73.9442),
    "Queens": (40.7282, -73.7949),
    "Bronx": (40.8448, -73.8648),
    "Staten Island": (40.5795, -74.1502),
}

TIME_OF_DAY = [(6, 9, "morning_rush"), (10, 15, "midday"), (16, 19, "evening_rush")]
MOBILITY_COLUMNS = ["trip_count", "revenue_usd", "pm25", "no2", "o3"]
COLUMNS = [
    "time", "borough", *HOURLY_FIELDS.values(), "temp_band", "wind_band", "is_raining",
    "time_of_day", "is_weekend", *MOBILITY_COLUMNS, "source",
]
UPSERT = (
    f"INSERT INTO weather_enriched ({', '.join(COLUMNS)}) VALUES ({', '.join(['%s'] * len(COLUMNS))}) "
    f"ON CONFLICT (time, borough) DO UPDATE SET "
    f"{', '.join(f'{column} = EXCLUDED.{column}' for column in COLUMNS[2:])}, loaded_at = now()"
)


def log(message):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}")


def fetch_borough(url, borough, latitude, longitude, window):
    params = {"latitude": latitude, "longitude": longitude, "hourly": ",".join(HOURLY_FIELDS), "timezone": "GMT", **window}
    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    hourly = pd.DataFrame(response.json()["hourly"]).rename(columns=HOURLY_FIELDS)
    return hourly.assign(time=pd.to_datetime(hourly["time"], utc=True), borough=borough)


def fetch_weather(url, window):
    frames = [fetch_borough(url, borough, lat, lon, window) for borough, (lat, lon) in BOROUGH_CENTROIDS.items()]
    return pd.concat(frames, ignore_index=True)


def band(values, edges, labels):
    return pd.cut(values, bins=edges, labels=labels, right=False).astype(str)


def time_of_day(hour):
    return next((name for start, end, name in TIME_OF_DAY if start <= hour <= end), "night")


def add_features(weather):
    local_time = weather["time"].dt.tz_convert(LOCAL_TIMEZONE)
    return weather.assign(
        calendar_date=local_time.dt.strftime("%Y-%m-%d"),
        hour_of_day=local_time.dt.hour,
        temp_band=band(weather["temperature_c"], [-float("inf"), 5, 15, float("inf")], ["cold", "mild", "warm"]),
        wind_band=band(weather["wind_speed_kmh"], [-float("inf"), 10, 25, float("inf")], ["calm", "breeze", "windy"]),
        is_raining=weather["precipitation_mm"] > 0.1,
        time_of_day=local_time.dt.hour.map(time_of_day),
        is_weekend=local_time.dt.day_of_week >= 5,
    )


def load_mobility():
    mobility = pd.read_csv(MOBILITY_FILE).rename(columns={"pm25_avg": "pm25", "no2_avg": "no2", "o3_avg": "o3"})
    return mobility[["calendar_date", "hour_of_day", "borough", *MOBILITY_COLUMNS]]


def enrich(weather, source):
    keys = ["calendar_date", "hour_of_day", "borough"]
    enriched = add_features(weather).merge(load_mobility(), on=keys, how="left")
    return enriched.assign(source=source)[COLUMNS]


def to_records(frame):
    clean = frame.astype(object).where(frame.notna(), None)
    return [tuple(row) for row in clean.itertuples(index=False, name=None)]


def upsert(connection, frame):
    with connection.cursor() as cursor:
        cursor.executemany(UPSERT, to_records(frame))
    return len(frame)


def log_run(connection, mode, rows, status):
    connection.execute("INSERT INTO job_runs (mode, rows_upserted, status) VALUES (%s, %s, %s)", (mode, rows, status))
    log(f"{mode}: {rows} rows, {status}")


def run_once(connection, mode, url, window):
    try:
        log_run(connection, mode, upsert(connection, enrich(fetch_weather(url, window), mode)), "success")
    except (requests.RequestException, psycopg.Error) as error:
        log_run(connection, mode, 0, f"failed: {error}")


def needs_backfill(connection):
    return connection.execute("SELECT count(*) FROM weather_enriched WHERE source = 'archive'").fetchone()[0] == 0


def main():
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        if needs_backfill(connection):
            run_once(connection, "archive", ARCHIVE_URL, BACKFILL_WINDOW)
        while True:
            run_once(connection, "forecast", FORECAST_URL, RECENT_WINDOW)
            log(f"sleeping {INTERVAL_MINUTES} min")
            time.sleep(INTERVAL_MINUTES * 60)


if __name__ == "__main__":
    main()
