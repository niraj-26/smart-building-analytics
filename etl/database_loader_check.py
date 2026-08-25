"""
Test the PostgreSQL incremental loader.

This script:
1. Reads cleaned sensor data.
2. Sends it to PostgreSQL.
3. Reports inserted and duplicate rows.
"""


import pandas as pd

from etl.load_to_database import (
    insert_sensor_data
)


# ============================================================
# PROCESSED DATA PATH
# ============================================================

PROCESSED_PATH = (
    "data/processed/"
    "cleaned_sensor_data.csv"
)


# ============================================================
# MAIN TEST
# ============================================================

def main():

    print(
        "\nLoading processed sensor data..."
    )

    df = pd.read_csv(
        PROCESSED_PATH
    )

    # Convert timestamp back to datetime.
    df["timestamp"] = pd.to_datetime(
        df["timestamp"]
    )

    print(
        f"Rows loaded from processed CSV: "
        f"{len(df)}"
    )

    # Insert data into PostgreSQL.
    inserted_rows = insert_sensor_data(
        df
    )

    print(
        "\nDatabase loading completed."
    )

    print(
        f"Rows inserted: {inserted_rows}"
    )


if __name__ == "__main__":

    main()