"""
Application Logging Configuration

Purpose:
--------
Provide a centralized logging configuration
for the Smart Building Analytics Platform.

Logs are written to:

1. Console
2. logs/etl.log

This allows developers to monitor ETL
execution both during development and
after deployment.
"""

import logging
import os


# ============================================================
# LOG DIRECTORY
# ============================================================

LOG_DIR = "logs"


# ============================================================
# LOG FILE
# ============================================================

LOG_FILE = os.path.join(
    LOG_DIR,
    "etl.log"
)


# ============================================================
# CREATE LOG DIRECTORY
# ============================================================

os.makedirs(
    LOG_DIR,
    exist_ok=True
)


# ============================================================
# LOGGER CONFIGURATION
# ============================================================

logging.basicConfig(
    level=logging.INFO,

    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    ),

    handlers=[
        logging.FileHandler(
            LOG_FILE,
            encoding="utf-8"
        ),

        logging.StreamHandler()
    ]
)


# ============================================================
# LOGGER FUNCTION
# ============================================================

def get_logger(
    name: str
):
    """
    Return a configured logger.

    Parameters:
    -----------
    name:
        Name of the module using the logger.

    Returns:
    --------
    logging.Logger
    """

    return logging.getLogger(
        name
    )
