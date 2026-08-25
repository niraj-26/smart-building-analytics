"""
ETL State Manager

Purpose:
--------
Store and retrieve the last successfully processed
sensor-data timestamp.

This timestamp acts as a watermark for incremental ETL.

Example:

First run:
    2026-08-30 23:45:00

Next run:
    Process only records newer than
    2026-08-30 23:45:00
"""

import json
import os

from datetime import datetime


# ============================================================
# CONFIGURATION
# ============================================================

STATE_DIR = "state"

STATE_FILE = os.path.join(
    STATE_DIR,
    "etl_state.json"
)


# ============================================================
# GET LAST PROCESSED TIMESTAMP
# ============================================================

def get_last_processed_timestamp():
    """
    Read the last successfully processed timestamp
    from the ETL state file.

    Returns:
    --------
    datetime or None
    """

    # If state file does not exist,
    # this is the first ETL run.
    if not os.path.exists(
        STATE_FILE
    ):
        return None

    with open(
        STATE_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        state = json.load(
            file
        )

    timestamp = state.get(
        "last_processed_timestamp"
    )

    if not timestamp:
        return None

    return datetime.fromisoformat(
        timestamp
    )


# ============================================================
# SAVE LAST PROCESSED TIMESTAMP
# ============================================================

def save_last_processed_timestamp(
    timestamp: datetime
):
    """
    Save the latest successfully processed timestamp.

    The state is updated only after the ETL
    processing has completed successfully.
    """

    # Create state directory if needed.
    os.makedirs(
        STATE_DIR,
        exist_ok=True
    )

    state = {
        "last_processed_timestamp":
            timestamp.isoformat()
    }

    with open(
        STATE_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            state,
            file,
            indent=4
        )