from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BRONZE_TAXI_FILE = DATA_DIR / "yellow_tripdata_2024-01.parquet"
SAMPLE_DATE = "2024-01-15"

TAXI_COLUMNS = {
    "VendorID": "vendor_id",
    "tpep_pickup_datetime": "pickup_ts",
    "tpep_dropoff_datetime": "dropoff_ts",
    "passenger_count": "passenger_count",
    "trip_distance": "trip_distance",
    "PULocationID": "pickup_zone_id",
    "DOLocationID": "dropoff_zone_id",
    "payment_type": "payment_type",
    "fare_amount": "fare_amount",
    "tip_amount": "tip_amount",
    "total_amount": "total_amount",
}


def with_duration(trips):
    seconds = (trips["dropoff_ts"] - trips["pickup_ts"]).dt.total_seconds()
    return trips.assign(duration_min=(seconds / 60).round(2))


def bronze_taxi():
    trips = pd.read_parquet(BRONZE_TAXI_FILE, columns=list(TAXI_COLUMNS)).rename(columns=TAXI_COLUMNS)
    same_day = trips[trips["pickup_ts"].dt.strftime("%Y-%m-%d") == SAMPLE_DATE]
    return with_duration(same_day).reset_index(drop=True)


def silver_taxi():
    return pd.read_parquet(DATA_DIR / "silver_taxi_sample.parquet")


def silver_air_quality():
    return pd.read_parquet(DATA_DIR / "silver_air_quality.parquet")


DATASETS = {
    "bronze": ("taxi_trips", bronze_taxi),
    "silver": ("taxi_trips", silver_taxi),
    "air": ("air_quality", silver_air_quality),
}
