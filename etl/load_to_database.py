"""
Incremental PostgreSQL Loader

Purpose:
--------
Load cleaned sensor data into PostgreSQL.

Features:
---------
1. Uses SQLAlchemy for database communication.
2. Inserts sensor readings in batches.
3. Prevents duplicate records.
4. Uses PostgreSQL ON CONFLICT DO NOTHING.
5. Returns the number of successfully inserted rows.

Database uniqueness:
--------------------
(sensor_id, timestamp)

This ensures that the same sensor cannot
have two readings for the same timestamp.
"""


import pandas as pd

from sqlalchemy.dialects.postgresql import insert

from app.database.connection import engine


# ============================================================
# DATABASE TABLE NAME
# ============================================================

TABLE_NAME = "sensor_readings"


# ============================================================
# INSERT SENSOR DATA
# ============================================================

def insert_sensor_data(
    df: pd.DataFrame
):
    """
    Insert sensor readings into PostgreSQL.

    Duplicate records are ignored using:

        ON CONFLICT (sensor_id, timestamp)
        DO NOTHING

    Parameters:
    -----------
    df:
        Cleaned sensor DataFrame.

    Returns:
    --------
    int
        Number of rows inserted.
    """

    # --------------------------------------------------------
    # Check whether DataFrame contains data.
    # --------------------------------------------------------

    if df.empty:

        print(
            "No data available for database insertion."
        )

        return 0

    # --------------------------------------------------------
    # Convert DataFrame into records.
    # --------------------------------------------------------

    records = df[
        [
            "sensor_id",
            "timestamp",
            "temperature",
            "humidity",
            "occupancy",
            "power_kw"
        ]
    ].to_dict(
        orient="records"
    )

    print(
        f"\nPreparing {len(records)} "
        "records for PostgreSQL..."
    )

    # --------------------------------------------------------
    # Get PostgreSQL table metadata.
    # --------------------------------------------------------

    from sqlalchemy import MetaData, Table

    metadata = MetaData()

    sensor_table = Table(
        TABLE_NAME,
        metadata,
        autoload_with=engine
    )

    # --------------------------------------------------------
    # Build PostgreSQL INSERT statement.
    # --------------------------------------------------------

    statement = insert(
        sensor_table
    ).values(
        records
    )

    # --------------------------------------------------------
    # Handle duplicate records.
    # --------------------------------------------------------

    statement = statement.on_conflict_do_nothing(
        index_elements=[
            "sensor_id",
            "timestamp"
        ]
    )

    # --------------------------------------------------------
    # Execute database operation.
    # --------------------------------------------------------

    with engine.begin() as connection:

        result = connection.execute(
            statement
        )

    # --------------------------------------------------------
    # Number of inserted rows.
    # --------------------------------------------------------

    inserted_rows = result.rowcount

    skipped_rows = (
        len(records)
        - inserted_rows
    )

    print(
        f"\nInserted rows: {inserted_rows}"
    )

    print(
        f"Skipped duplicate rows: "
        f"{skipped_rows}"
    )

    return inserted_rows