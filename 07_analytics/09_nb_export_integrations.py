# %%
%run nb_common

# %%
import os

EXPORT_FOLDER = "/lakehouse/default/Files/exports"
SAMPLE_DATE = "2024-01-15"


def gold(table):
    return read_table(GOLD_LAKEHOUSE, table)


def silver(table):
    return read_table(SILVER_LAKEHOUSE, table)


def mobility_air_hourly():
    dates = gold("dim_date").select("date_key", "calendar_date", "is_weekend")
    hourly = gold("fact_mobility_air_hourly").join(gold("dim_borough"), "borough_key").join(dates, "date_key")
    return hourly.select(
        "calendar_date", "hour_of_day", "time_of_day", "borough", "is_weekend",
        "trip_count", "revenue_usd", "pm25_avg", "no2_avg", "o3_avg",
    ).orderBy("calendar_date", "hour_of_day", "borough")


def daily_city():
    taxi = gold("fact_taxi_daily").groupBy("date_key").agg(
        F.sum("trip_count").alias("trips"),
        rounded_sum("revenue_usd", "revenue_usd"),
        rounded_sum("revenue_eur", "revenue_eur"),
    )
    air = gold("fact_air_quality_daily").groupBy("date_key").pivot("parameter", AIR_PARAMETERS).agg(F.round(F.avg("avg_value"), 3))
    dates = gold("dim_date").select("date_key", "calendar_date")
    return dates.join(taxi, "date_key").join(air, "date_key", "left").drop("date_key").orderBy("calendar_date")


def silver_taxi_sample():
    return silver("silver_taxi_trips").filter(F.col("pickup_date") == SAMPLE_DATE)


def save(df, file_name):
    path = f"{EXPORT_FOLDER}/{file_name}"
    frame = df.toPandas()
    if file_name.endswith(".csv"):
        frame.to_csv(path, index=False)
    else:
        frame.to_parquet(path, index=False)
    print(f"{file_name}: {len(frame):,} rows")


# %%
os.makedirs(EXPORT_FOLDER, exist_ok=True)
save(mobility_air_hourly(), "mobility_air_hourly.csv")
save(daily_city(), "daily_city.csv")
save(silver_taxi_sample(), "silver_taxi_sample.parquet")
save(silver("silver_air_quality"), "silver_air_quality.parquet")