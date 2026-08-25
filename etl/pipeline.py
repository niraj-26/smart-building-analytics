"""
Smart Building ETL Pipeline

Purpose:
--------
Orchestrate the complete sensor-data ETL workflow.

Pipeline:
---------
1. Extract raw sensor data
2. Apply incremental watermark
3. Clean new records
4. Validate cleaned records
5. Save processed records
6. Load records into PostgreSQL
7. Update ETL watermark only after successful database loading

This module acts as the main entry point for the ETL pipeline.
"""

import pandas as pd

from etl.load_data import (
    load_raw_data,
    clean_data,
    validate_data,
    save_processed_data,
    get_new_records
)

from etl.load_to_database import (
    insert_sensor_data
)

from etl.state_manager import (
    save_last_processed_timestamp
)


# ============================================================
# MAIN ETL PIPELINE
# ============================================================

def run_pipeline():
    """
    Execute the complete incremental ETL pipeline.

    Returns:
    --------
    dict
        Pipeline execution summary.
    """

    print("\n" + "=" * 70)

    print(
        "SMART BUILDING ETL PIPELINE"
    )

    print("=" * 70)

    # --------------------------------------------------------
    # STEP 1 — EXTRACT
    # --------------------------------------------------------

    print(
        "\n[1/6] Extracting raw sensor data..."
    )

    raw_df = load_raw_data()

    raw_rows = len(raw_df)

    print(
        f"Raw rows extracted: {raw_rows}"
    )

    # --------------------------------------------------------
    # STEP 2 — INCREMENTAL FILTER
    # --------------------------------------------------------

    print(
        "\n[2/6] Checking for new records..."
    )

    new_df = get_new_records(
        raw_df
    )

    new_rows = len(new_df)

    # --------------------------------------------------------
    # NO NEW DATA
    # --------------------------------------------------------

    if new_df.empty:

        print(
            "\nNo new records found."
        )

        print(
            "ETL pipeline completed with no new data."
        )

        return {
            "status": "success",
            "raw_rows": raw_rows,
            "new_rows": 0,
            "cleaned_rows": 0,
            "inserted_rows": 0,
            "skipped_rows": 0
        }

    # --------------------------------------------------------
    # STEP 3 — TRANSFORM
    # --------------------------------------------------------

    print(
        "\n[3/6] Cleaning new sensor data..."
    )

    cleaned_df = clean_data(
        new_df
    )

    cleaned_rows = len(
        cleaned_df
    )

    print(
        f"Rows after cleaning: {cleaned_rows}"
    )

    # --------------------------------------------------------
    # SAFETY CHECK
    # --------------------------------------------------------

    if cleaned_df.empty:

        print(
            "\nNo valid records remain after cleaning."
        )

        return {
            "status": "success",
            "raw_rows": raw_rows,
            "new_rows": new_rows,
            "cleaned_rows": 0,
            "inserted_rows": 0,
            "skipped_rows": new_rows
        }

    # --------------------------------------------------------
    # STEP 4 — VALIDATION
    # --------------------------------------------------------

    print(
        "\n[4/6] Validating cleaned data..."
    )

    validate_data(
        cleaned_df
    )

    # --------------------------------------------------------
    # STEP 5 — SAVE PROCESSED DATA
    # --------------------------------------------------------

    print(
        "\n[5/6] Saving processed data..."
    )

    save_processed_data(
        cleaned_df
    )

    # --------------------------------------------------------
    # STEP 6 — LOAD INTO POSTGRESQL
    # --------------------------------------------------------

    print(
        "\n[6/6] Loading data into PostgreSQL..."
    )

    inserted_rows = insert_sensor_data(
        cleaned_df
    )

    skipped_rows = (
        len(cleaned_df)
        - inserted_rows
    )

    # --------------------------------------------------------
    # UPDATE WATERMARK
    # --------------------------------------------------------

    latest_timestamp = (
        cleaned_df["timestamp"].max()
    )

    save_last_processed_timestamp(
        latest_timestamp
    )

    print(
        "\nETL watermark updated successfully."
    )

    print(
        f"Latest processed timestamp: "
        f"{latest_timestamp}"
    )

    # --------------------------------------------------------
    # FINAL SUMMARY
    # --------------------------------------------------------

    print(
        "\n" + "=" * 70
    )

    print(
        "ETL PIPELINE SUMMARY"
    )

    print("=" * 70)

    print(
        f"Raw rows:              {raw_rows}"
    )

    print(
        f"New rows:              {new_rows}"
    )

    print(
        f"Cleaned rows:          {cleaned_rows}"
    )

    print(
        f"Inserted rows:         {inserted_rows}"
    )

    print(
        f"Skipped duplicates:    {skipped_rows}"
    )

    print(
        f"Latest timestamp:      {latest_timestamp}"
    )

    print(
        "Pipeline status:       SUCCESS"
    )

    print(
        "=" * 70
    )

    return {
        "status": "success",
        "raw_rows": raw_rows,
        "new_rows": new_rows,
        "cleaned_rows": cleaned_rows,
        "inserted_rows": inserted_rows,
        "skipped_rows": skipped_rows,
        "latest_timestamp": str(
            latest_timestamp
        )
    }


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_pipeline()