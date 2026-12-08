import great_expectations as gx

E = gx.expectations

TRIP_IDENTITY = ["vendor_id", "pickup_ts", "dropoff_ts", "pickup_zone_id", "dropoff_zone_id", "total_amount"]
NYC_BOUNDS = {"latitude": (40.49, 40.92), "longitude": (-74.26, -73.70)}


def not_null(columns, mostly=1.0):
    return [E.ExpectColumnValuesToNotBeNull(column=column, mostly=mostly) for column in columns]


def taxi_trip_expectations():
    return [
        E.ExpectTableRowCountToBeBetween(min_value=1),
        *not_null(["pickup_ts", "dropoff_ts", "pickup_zone_id", "fare_amount", "total_amount"]),
        *not_null(["passenger_count"], mostly=0.9),
        E.ExpectColumnValuesToBeBetween(column="duration_min", min_value=1, max_value=240),
        E.ExpectColumnValuesToBeBetween(column="trip_distance", min_value=0.1, max_value=200),
        E.ExpectColumnValuesToBeBetween(column="fare_amount", min_value=0),
        E.ExpectColumnValuesToBeBetween(column="total_amount", min_value=0, strict_min=True),
        E.ExpectColumnValuesToBeInSet(column="pickup_zone_id", value_set=list(range(1, 266))),
        E.ExpectColumnValuesToBeInSet(column="payment_type", value_set=[0, 1, 2, 3, 4, 5, 6]),
        E.ExpectCompoundColumnsToBeUnique(column_list=TRIP_IDENTITY),
        E.ExpectColumnMeanToBeBetween(column="fare_amount", min_value=10, max_value=30),
        E.ExpectColumnMedianToBeBetween(column="trip_distance", min_value=0.5, max_value=5),
        E.ExpectColumnQuantileValuesToBeBetween(
            column="fare_amount",
            quantile_ranges={"quantiles": [0.05, 0.5, 0.95], "value_ranges": [[0, 10], [5, 20], [30, 90]]},
        ),
    ]


def air_quality_expectations():
    return [
        E.ExpectTableRowCountToBeBetween(min_value=1),
        *not_null(["sensor_id", "measured_at", "value", "borough"]),
        E.ExpectColumnValuesToBeInSet(column="parameter", value_set=["pm25", "no2", "o3"]),
        E.ExpectColumnValuesToBeInSet(column="units", value_set=["µg/m³", "ppb"]),
        E.ExpectColumnValuesToBeBetween(column="value", min_value=0, max_value=500),
        *[E.ExpectColumnValuesToBeBetween(column=axis, min_value=low, max_value=high) for axis, (low, high) in NYC_BOUNDS.items()],
        E.ExpectCompoundColumnsToBeUnique(column_list=["sensor_id", "measured_at"]),
        E.ExpectColumnMeanToBeBetween(column="value", min_value=1, max_value=60),
    ]


SUITES = {"taxi_trips": taxi_trip_expectations, "air_quality": air_quality_expectations}
