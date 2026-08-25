"""
Automated ETL and Forecast Scheduler

Purpose:
--------
Run the Smart Building ETL pipeline and energy
forecasting pipeline automatically at fixed intervals.

Schedule:
---------
ETL:
    Every 15 minutes

Forecast:
    First run after 2 minutes
    Then every 15 minutes

ETL Pipeline:
-------------
1. Read raw sensor data
2. Clean data
3. Validate data
4. Save processed data

Forecast Pipeline:
------------------
1. Load historical sensor data
2. Generate energy forecast
3. Calculate forecast risk
4. Integrate anomaly information
5. Generate combined alert
"""

from datetime import datetime, timedelta

from apscheduler.schedulers.blocking import (
    BlockingScheduler
)

from etl.pipeline import (
    run_pipeline
)

from app.database.connection import (
    SessionLocal
)

from app.services.forecast_service import (
    get_forecast_with_risk
)

from app.logging_config import (
    get_logger
)


logger = get_logger(
    "etl_scheduler"
)


# ============================================================
# ETL JOB
# ============================================================

def run_etl_job():
    """
    Execute the complete Smart Building ETL pipeline.

    The scheduler delegates the actual ETL work
    to etl.pipeline.run_pipeline().
    """

    logger.info(
        "Scheduled ETL job started."
    )

    try:

        result = run_pipeline()

        logger.info(
            "Scheduled ETL job completed."
        )

        logger.info(
            "ETL result: %s",
            result
        )

    except Exception as error:

        logger.error(
            "Scheduled ETL job failed: %s",
            error,
            exc_info=True
        )


# ============================================================
# FORECAST JOB
# ============================================================

def run_forecast_job():
    """
    Generate the latest energy forecast and
    calculate combined forecast/anomaly risk.

    The scheduler delegates forecasting logic
    to the forecast service.
    """

    logger.info(
        "Scheduled forecast job started."
    )

    db = SessionLocal()

    try:

        # ----------------------------------------------------
        # Generate 7-day forecast with risk analysis
        # ----------------------------------------------------

        result = get_forecast_with_risk(
            db=db,
            days=7
        )

        logger.info(
            "Scheduled forecast job completed."
        )

        logger.info(
            "Forecast result: %s",
            result
        )

    except Exception as error:

        logger.error(
            "Scheduled forecast job failed: %s",
            error,
            exc_info=True
        )

    finally:

        db.close()

        logger.info(
            "Forecast database session closed."
        )


# ============================================================
# SCHEDULER
# ============================================================

def start_scheduler():
    """
    Create and start the ETL and Forecast scheduler.
    """

    # --------------------------------------------------------
    # Create blocking scheduler
    # --------------------------------------------------------

    scheduler = BlockingScheduler()

    # --------------------------------------------------------
    # Add ETL Job
    # --------------------------------------------------------

    scheduler.add_job(
        run_etl_job,

        trigger="interval",

        minutes=15,

        id="building_etl_job",

        misfire_grace_time=300,

        max_instances=1,

        replace_existing=True
    )

    # --------------------------------------------------------
    # Add Forecast Job
    # --------------------------------------------------------

    scheduler.add_job(
        run_forecast_job,

        trigger="interval",

        minutes=15,

        id="building_forecast_job",

        # Run the first forecast 2 minutes
        # after the scheduler starts.
        next_run_time=(
            datetime.now()
            + timedelta(minutes=2)
        ),

        misfire_grace_time=300,

        max_instances=1,

        replace_existing=True
    )

    # --------------------------------------------------------
    # Startup Message
    # --------------------------------------------------------

    print(
        "\n" + "=" * 60
    )

    print(
        "SMART BUILDING ETL & FORECAST SCHEDULER"
    )

    print(
        "=" * 60
    )

    print(
        "\nScheduler started successfully."
    )

    print(
        "\nScheduled Jobs:"
    )

    print(
        "  1. ETL Pipeline    : Every 15 minutes"
    )

    print(
        "  2. Forecast + Risk : First run after 2 minutes,"
    )

    print(
        "                       then every 15 minutes"
    )

    print(
        "\nPress CTRL + C to stop the scheduler."
    )

    print(
        "=" * 60
    )

    # --------------------------------------------------------
    # Start Scheduler
    # --------------------------------------------------------

    try:

        scheduler.start()

    except KeyboardInterrupt:

        logger.info(
            "Stopping scheduler..."
        )

        scheduler.shutdown()

        logger.info(
            "Scheduler stopped successfully."
        )


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":

    start_scheduler()