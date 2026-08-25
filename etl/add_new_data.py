"""
Simulate new sensor readings arriving
after the previous ETL run.

This is only for development/testing.

In a real building, these records would
come from IoT sensors or an ingestion API.
"""

import pandas as pd


DATA_PATH = (
    "data/synthetic/"
    "synthetic_sensor_data.csv"
)


def add_new_sensor_data():

    # Read existing raw data.
    df = pd.read_csv(
        DATA_PATH
    )

    # Convert timestamp.
    df["timestamp"] = pd.to_datetime(
        df["timestamp"]
    )

    # Get latest timestamp.
    latest_timestamp = (
        df["timestamp"].max()
    )

    print(
        f"Current latest timestamp: "
        f"{latest_timestamp}"
    )

    # Generate 4 new readings.
    # Since data frequency is 15 minutes,
    # these represent the next hour.
    new_timestamps = pd.date_range(
        start=(
            latest_timestamp
            + pd.Timedelta(minutes=15)
        ),
        periods=4,
        freq="15min"
    )

    new_records = []

    for timestamp in new_timestamps:

        new_records.append(
            {
                "sensor_id": 1,
                "timestamp": timestamp,
                "temperature": 22.5,
                "humidity": 48.0,
                "occupancy": 6,
                "power_kw": 7.2
            }
        )

    new_df = pd.DataFrame(
        new_records
    )

    # Add new records to existing data.
    df = pd.concat(
        [
            df,
            new_df
        ],
        ignore_index=True
    )

    # Save updated raw dataset.
    df.to_csv(
        DATA_PATH,
        index=False
    )

    print(
        "\nNew sensor records added:"
    )

    print(
        new_df
    )

    print(
        f"\nTotal rows now: {len(df)}"
    )


if __name__ == "__main__":

    add_new_sensor_data()