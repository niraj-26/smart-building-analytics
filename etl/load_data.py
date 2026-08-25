import pandas as pd

from app.database.connection import engine
from etl.state_manager import (
    get_last_processed_timestamp,
    save_last_processed_timestamp
)


# Raw input dataset.
DATA_PATH = "data/synthetic/synthetic_sensor_data.csv"

# Cleaned dataset output.
PROCESSED_PATH = "data/processed/cleaned_sensor_data.csv"

# PostgreSQL target table.
TABLE_NAME = "sensor_readings"


def load_raw_data():
    """Extract sensor data from the raw CSV file."""

    df = pd.read_csv(DATA_PATH)

    print(f"Loaded {len(df)} rows from CSV.")

    return df


def get_new_records(df):
    """
    Return only records that have not been
    processed during the previous ETL run.

    The timestamp column acts as the ETL watermark.
    """

    last_timestamp = (
        get_last_processed_timestamp()
    )

    # --------------------------------------------------------
    # First ETL run
    # --------------------------------------------------------

    if last_timestamp is None:

        print(
            "\nNo previous ETL state found."
        )

        print(
            "This is the first ETL run."
        )

        print(
            f"Records available: {len(df)}"
        )

        return df

    # --------------------------------------------------------
    # Incremental ETL run
    # --------------------------------------------------------

    print(
        "\nLast processed timestamp:"
    )

    print(
        last_timestamp
    )

    # Make sure timestamp column is datetime.
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    # Select only new records.
    new_df = df[
        df["timestamp"] > last_timestamp
    ].copy()

    print(
        f"New records found: {len(new_df)}"
    )

    print(
        f"Old records skipped: "
        f"{len(df) - len(new_df)}"
    )

    return new_df


def clean_data(df):
    """
    Transform raw sensor data.

    Cleaning operations:
    - Convert timestamps.
    - Remove invalid timestamps.
    - Remove duplicate readings.
    - Remove invalid power values.
    - Validate temperature.
    - Validate humidity.
    """

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["timestamp"]
    )

    df = df.drop_duplicates(
        subset=["sensor_id", "timestamp"]
    )

    df = df[
        df["power_kw"] >= 0
    ]

    df = df[
        (df["temperature"] >= -50)
        & (df["temperature"] <= 100)
    ]

    df = df[
        (df["humidity"] >= 0)
        & (df["humidity"] <= 100)
    ]

    return df


def validate_data(df):
    """Validate the cleaned dataset."""

    print("\nData validation report")
    print("----------------------")

    print(f"Total rows: {len(df)}")

    print("\nMissing values:")
    print(df.isnull().sum())

    print(
        f"\nDuplicate rows: "
        f"{df.duplicated().sum()}"
    )

    print(
        f"Power range: "
        f"{df['power_kw'].min():.2f} - "
        f"{df['power_kw'].max():.2f} kW"
    )

    print(
        f"Temperature range: "
        f"{df['temperature'].min():.2f} - "
        f"{df['temperature'].max():.2f} °C"
    )

    print(
        f"Humidity range: "
        f"{df['humidity'].min():.2f} - "
        f"{df['humidity'].max():.2f}%"
    )


def save_processed_data(df):
    """Save cleaned data as a processed CSV file."""

    df.to_csv(
        PROCESSED_PATH,
        index=False
    )

    print(
        f"\nProcessed data saved to "
        f"{PROCESSED_PATH}"
    )


def load_to_database(df):
    """Load cleaned sensor data into PostgreSQL."""

    df.to_sql(
        TABLE_NAME,
        con=engine,
        if_exists="append",
        index=False
    )

    print(
        f"\nLoaded {len(df)} rows "
        f"into PostgreSQL table "
        f"'{TABLE_NAME}'."
    )


def main():

    # --------------------------------------------------------
    # STEP 1 — Extract
    # --------------------------------------------------------

    df = load_raw_data()

    print(
        "\nRaw records:"
    )

    print(
        len(df)
    )

    # --------------------------------------------------------
    # STEP 2 — Incremental filtering
    # --------------------------------------------------------

    df = get_new_records(
        df
    )

    # --------------------------------------------------------
    # No new data
    # --------------------------------------------------------

    if df.empty:

        print(
            "\nNo new records to process."
        )

        return

    # --------------------------------------------------------
    # STEP 3 — Clean
    # --------------------------------------------------------

    print(
        "\nCleaning new records..."
    )

    df = clean_data(
        df
    )

    # --------------------------------------------------------
    # STEP 4 — Validate
    # --------------------------------------------------------

    validate_data(
        df
    )

    # --------------------------------------------------------
    # STEP 5 — Save
    # --------------------------------------------------------

    save_processed_data(
        df
    )

    # --------------------------------------------------------
    # STEP 6 — Update watermark
    # --------------------------------------------------------

    latest_timestamp = (
        df["timestamp"].max()
    )

    save_last_processed_timestamp(
        latest_timestamp
    )

    print(
        "\nETL state updated."
    )

    print(
        f"Last processed timestamp: "
        f"{latest_timestamp}"
    )


if __name__ == "__main__":
    main()