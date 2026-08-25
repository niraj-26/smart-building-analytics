from datetime import date, datetime, timedelta

import pandas as pd
from sqlalchemy import text


from app.database.connection import engine


INTERVAL_HOURS = 0.25


def _date_bounds(target_date: date):
    start = datetime.combine(target_date, datetime.min.time())
    end = start + timedelta(days=1)
    return start, end


def get_data_range():
    query = text("""
        SELECT
            MIN(timestamp) AS min_timestamp,
            MAX(timestamp) AS max_timestamp,
            COUNT(*) AS total_readings,
            COUNT(DISTINCT sensor_id) AS sensor_count
        FROM sensor_readings
    """)
    with engine.connect() as connection:
        row = connection.execute(query).mappings().one()

    return {
        "min_timestamp": row["min_timestamp"],
        "max_timestamp": row["max_timestamp"],
        "total_readings": int(row["total_readings"] or 0),
        "sensor_count": int(row["sensor_count"] or 0),
    }


def get_energy_metrics(start: datetime, end: datetime):
    query = text("""
        SELECT
            COUNT(*) AS reading_count,
            COALESCE(SUM(power_kw), 0) * :interval_hours
                AS total_energy_kwh,
            AVG(power_kw) AS average_power_kw,
            MAX(power_kw) AS peak_power_kw,
            MIN(power_kw) AS minimum_power_kw
        FROM sensor_readings
        WHERE timestamp >= :start
          AND timestamp < :end
    """)

    with engine.connect() as connection:
        row = connection.execute(
            query,
            {
                "start": start,
                "end": end,
                "interval_hours": INTERVAL_HOURS,
            },
        ).mappings().one()

    return {
        "start": start,
        "end": end,
        "reading_count": int(row["reading_count"] or 0),
        "total_energy_kwh": round(float(row["total_energy_kwh"] or 0), 2),
        "average_power_kw": round(float(row["average_power_kw"] or 0), 2),
        "peak_power_kw": round(float(row["peak_power_kw"] or 0), 2),
        "minimum_power_kw": round(float(row["minimum_power_kw"] or 0), 2),
    }


def get_energy_timeseries(start: datetime, end: datetime):
    query = text("""
        SELECT timestamp, sensor_id, power_kw
        FROM sensor_readings
        WHERE timestamp >= :start
          AND timestamp < :end
        ORDER BY timestamp, sensor_id
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            {"start": start, "end": end},
        ).mappings().all()

    return [
        {
            "timestamp": row["timestamp"].isoformat(),
            "sensor_id": int(row["sensor_id"]),
            "power_kw": round(float(row["power_kw"] or 0), 2),
        }
        for row in rows
    ]


def get_occupancy_timeseries(start: datetime, end: datetime):
    query = text("""
        SELECT timestamp, sensor_id, occupancy
        FROM sensor_readings
        WHERE timestamp >= :start
          AND timestamp < :end
        ORDER BY timestamp, sensor_id
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            {"start": start, "end": end},
        ).mappings().all()

    return [
        {
            "timestamp": row["timestamp"].isoformat(),
            "sensor_id": int(row["sensor_id"]),
            "occupancy": float(row["occupancy"] or 0),
        }
        for row in rows
    ]


def get_occupancy_metrics(start: datetime, end: datetime):
    query = text("""
        SELECT
            COUNT(*) AS reading_count,
            AVG(occupancy) AS average_occupancy,
            MAX(occupancy) AS peak_occupancy,
            SUM(CASE WHEN occupancy > 0 THEN 1 ELSE 0 END)
                AS occupied_readings
        FROM sensor_readings
        WHERE timestamp >= :start
          AND timestamp < :end
    """)

    with engine.connect() as connection:
        row = connection.execute(
            query,
            {"start": start, "end": end},
        ).mappings().one()

    count = int(row["reading_count"] or 0)
    occupied = int(row["occupied_readings"] or 0)

    return {
        "start": start,
        "end": end,
        "reading_count": count,
        "average_occupancy": round(
            float(row["average_occupancy"] or 0), 2
        ),
        "peak_occupancy": int(row["peak_occupancy"] or 0),
        "occupancy_rate_percent": round(
            occupied / count * 100, 2
        ) if count else 0.0,
    }


def get_comfort_metrics(target_date: date):
    start, end = _date_bounds(target_date)

    query = text("""
        SELECT
            sensor_id,
            AVG(temperature) AS average_temperature,
            AVG(humidity) AS average_humidity,
            AVG(occupancy) AS average_occupancy,
            MAX(occupancy) AS maximum_occupancy,
            COUNT(*) AS reading_count
        FROM sensor_readings
        WHERE timestamp >= :start
          AND timestamp < :end
        GROUP BY sensor_id
        ORDER BY sensor_id
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            {"start": start, "end": end},
        ).mappings().all()

    sensors = {}
    for row in rows:
        sensors[str(row["sensor_id"])] = {
            "average_temperature": round(
                float(row["average_temperature"] or 0), 2
            ),
            "average_humidity": round(
                float(row["average_humidity"] or 0), 2
            ),
            "average_occupancy": round(
                float(row["average_occupancy"] or 0), 2
            ),
            "maximum_occupancy": int(
                row["maximum_occupancy"] or 0
            ),
            "reading_count": int(row["reading_count"] or 0),
        }

    return {
        "date": target_date.isoformat(),
        "sensors": sensors,
    }


def get_comfort_analytics(days: int | None = None):
    query = """
        SELECT
            AVG(temperature) AS average_temperature,
            AVG(humidity) AS average_humidity,
            MIN(temperature) AS minimum_temperature,
            MAX(temperature) AS maximum_temperature,
            MIN(humidity) AS minimum_humidity,
            MAX(humidity) AS maximum_humidity
        FROM sensor_readings
    """
    params = {}

    if days is not None:
        query += """
            WHERE timestamp >= (
                SELECT MAX(timestamp)
                FROM sensor_readings
            ) - (:days * INTERVAL '1 day')
        """
        params["days"] = days

    with engine.connect() as connection:
        row = connection.execute(text(query), params).mappings().one()

    avg_temp = float(row["average_temperature"] or 0)
    avg_humidity = float(row["average_humidity"] or 0)

    if 20 <= avg_temp <= 26 and 30 <= avg_humidity <= 60:
        status = "Comfortable"
    elif 18 <= avg_temp <= 28 and 20 <= avg_humidity <= 70:
        status = "Moderate"
    else:
        status = "Uncomfortable"

    return {
        "average_temperature": round(avg_temp, 2),
        "average_humidity": round(avg_humidity, 2),
        "minimum_temperature": round(
            float(row["minimum_temperature"] or 0), 2
        ),
        "maximum_temperature": round(
            float(row["maximum_temperature"] or 0), 2
        ),
        "minimum_humidity": round(
            float(row["minimum_humidity"] or 0), 2
        ),
        "maximum_humidity": round(
            float(row["maximum_humidity"] or 0), 2
        ),
        "comfort_status": status,
    }


def get_occupancy_analytics(days: int | None = None):
    query = """
        SELECT
            AVG(occupancy) AS average_occupancy,
            MIN(occupancy) AS minimum_occupancy,
            MAX(occupancy) AS maximum_occupancy
        FROM sensor_readings
    """
    params = {}

    if days is not None:
        query += """
            WHERE timestamp >= (
                SELECT MAX(timestamp)
                FROM sensor_readings
            ) - (:days * INTERVAL '1 day')
        """
        params["days"] = days

    with engine.connect() as connection:
        row = connection.execute(text(query), params).mappings().one()

    return {
        "average_occupancy": round(
            float(row["average_occupancy"] or 0), 2
        ),
        "minimum_occupancy": int(row["minimum_occupancy"] or 0),
        "maximum_occupancy": int(row["maximum_occupancy"] or 0),
    }


def get_daily_analytics(days: int = 7):
    query = text("""
        SELECT
            DATE(timestamp) AS date,
            SUM(power_kw) * :interval_hours AS total_energy_kwh,
            AVG(power_kw) AS average_power,
            AVG(temperature) AS average_temperature,
            AVG(humidity) AS average_humidity,
            AVG(occupancy) AS average_occupancy,
            MAX(occupancy) AS maximum_occupancy,
            COUNT(*) AS reading_count
        FROM sensor_readings
        WHERE DATE(timestamp) >= (
            SELECT DATE(MAX(timestamp))
            FROM sensor_readings
        ) - ((:days - 1) * INTERVAL '1 day')
        GROUP BY DATE(timestamp)
        ORDER BY DATE(timestamp)
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            {"days": days, "interval_hours": INTERVAL_HOURS},
        ).mappings().all()

    return [
        {
            "date": row["date"].isoformat(),
            "total_energy_kwh": round(
                float(row["total_energy_kwh"] or 0), 2
            ),
            "average_power_kw": round(
                float(row["average_power"] or 0), 2
            ),
            "average_temperature": round(
                float(row["average_temperature"] or 0), 2
            ),
            "average_humidity": round(
                float(row["average_humidity"] or 0), 2
            ),
            "average_occupancy": round(
                float(row["average_occupancy"] or 0), 2
            ),
            "maximum_occupancy": int(
                row["maximum_occupancy"] or 0
            ),
            "reading_count": int(row["reading_count"] or 0),
        }
        for row in rows
    ]


def get_hourly_analytics(days: int = 1):
    query = text("""
        SELECT
            DATE_TRUNC('hour', timestamp) AS hour,
            SUM(power_kw) * :interval_hours AS energy_kwh,
            AVG(power_kw) AS average_power,
            AVG(temperature) AS average_temperature,
            AVG(humidity) AS average_humidity,
            AVG(occupancy) AS average_occupancy
        FROM sensor_readings
        WHERE timestamp >= (
            SELECT MAX(timestamp)
            FROM sensor_readings
        ) - (:days * INTERVAL '1 day')
        GROUP BY DATE_TRUNC('hour', timestamp)
        ORDER BY hour
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            {"days": days, "interval_hours": INTERVAL_HOURS},
        ).mappings().all()

    return [
        {
            "timestamp": row["hour"].isoformat(),
            "energy_kwh": round(float(row["energy_kwh"] or 0), 2),
            "average_power_kw": round(
                float(row["average_power"] or 0), 2
            ),
            "average_temperature": round(
                float(row["average_temperature"] or 0), 2
            ),
            "average_humidity": round(
                float(row["average_humidity"] or 0), 2
            ),
            "average_occupancy": round(
                float(row["average_occupancy"] or 0), 2
            ),
        }
        for row in rows
    ]


def get_sensor_wise_analytics(days: int | None = None):
    query = """
        SELECT
            sensor_id,
            COUNT(*) AS reading_count,
            SUM(power_kw) * :interval_hours AS total_energy,
            AVG(power_kw) AS average_power,
            MAX(power_kw) AS peak_power,
            AVG(temperature) AS average_temperature,
            AVG(humidity) AS average_humidity,
            AVG(occupancy) AS average_occupancy,
            MAX(occupancy) AS maximum_occupancy
        FROM sensor_readings
    """
    params = {"interval_hours": INTERVAL_HOURS}

    if days is not None:
        query += """
            WHERE timestamp >= (
                SELECT MAX(timestamp)
                FROM sensor_readings
            ) - (:days * INTERVAL '1 day')
        """
        params["days"] = days

    query += " GROUP BY sensor_id ORDER BY sensor_id"

    with engine.connect() as connection:
        rows = connection.execute(text(query), params).mappings().all()

    return {
        "days": days,
        "sensor_count": len(rows),
        "sensors": [
            {
                "sensor_id": int(row["sensor_id"]),
                "reading_count": int(row["reading_count"] or 0),
                "total_energy_kwh": round(
                    float(row["total_energy"] or 0), 2
                ),
                "average_power_kw": round(
                    float(row["average_power"] or 0), 2
                ),
                "peak_power_kw": round(
                    float(row["peak_power"] or 0), 2
                ),
                "average_temperature": round(
                    float(row["average_temperature"] or 0), 2
                ),
                "average_humidity": round(
                    float(row["average_humidity"] or 0), 2
                ),
                "average_occupancy": round(
                    float(row["average_occupancy"] or 0), 2
                ),
                "maximum_occupancy": int(
                    row["maximum_occupancy"] or 0
                ),
            }
            for row in rows
        ],
    }


def get_analytics_overview():
    query = text("""
        SELECT
            COUNT(*) AS reading_count,
            COALESCE(SUM(power_kw), 0) * :interval_hours AS total_energy,
            AVG(power_kw) AS average_power,
            MAX(power_kw) AS peak_power,
            AVG(temperature) AS average_temperature,
            AVG(humidity) AS average_humidity,
            AVG(occupancy) AS average_occupancy,
            MAX(occupancy) AS maximum_occupancy,
            COUNT(DISTINCT sensor_id) AS sensor_count
        FROM sensor_readings
    """)

    with engine.connect() as connection:
        row = connection.execute(
            query,
            {"interval_hours": INTERVAL_HOURS},
        ).mappings().one()

    return {
        "reading_count": int(row["reading_count"] or 0),
        "total_energy_kwh": round(
            float(row["total_energy"] or 0), 2
        ),
        "average_power_kw": round(
            float(row["average_power"] or 0), 2
        ),
        "peak_power_kw": round(
            float(row["peak_power"] or 0), 2
        ),
        "average_temperature": round(
            float(row["average_temperature"] or 0), 2
        ),
        "average_humidity": round(
            float(row["average_humidity"] or 0), 2
        ),
        "average_occupancy": round(
            float(row["average_occupancy"] or 0), 2
        ),
        "maximum_occupancy": int(
            row["maximum_occupancy"] or 0
        ),
        "sensor_count": int(row["sensor_count"] or 0),
    }
