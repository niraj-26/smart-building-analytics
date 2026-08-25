from datetime import datetime

import pandas as pd
from sqlalchemy.orm import Session

from app.models import Anomaly, SensorReading

ANOMALY_THRESHOLD = 2.5
HIGH_SEVERITY_THRESHOLD = 3.5

SUPPORTED_METRICS = {
    "power": "power_kw",
    "temperature": "temperature",
    "humidity": "humidity",
    "occupancy": "occupancy",
}


def calculate_severity(z_score: float) -> str:
    absolute_z = abs(float(z_score))
    if absolute_z >= HIGH_SEVERITY_THRESHOLD:
        return "HIGH"
    if absolute_z >= ANOMALY_THRESHOLD:
        return "MEDIUM"
    return "NORMAL"


def _reason(metric: str, z_score: float) -> str:
    direction = "high" if z_score > 0 else "low"
    labels = {
        "power": "Power consumption",
        "temperature": "Temperature",
        "humidity": "Humidity",
        "occupancy": "Occupancy",
    }
    return f"{labels[metric]} is unusually {direction}."


def detect_anomalies(
    db: Session,
    metric: str = "power",
    start: datetime | None = None,
    end: datetime | None = None,
):
    metric = metric.lower().strip()
    if metric not in SUPPORTED_METRICS:
        raise ValueError(
            f"Unsupported metric '{metric}'. "
            f"Supported metrics: {', '.join(SUPPORTED_METRICS)}."
        )

    column_name = SUPPORTED_METRICS[metric]
    column = getattr(SensorReading, column_name)

    query = db.query(
        SensorReading.reading_id,
        SensorReading.sensor_id,
        SensorReading.timestamp,
        column.label("value"),
    )

    if start is not None:
        query = query.filter(SensorReading.timestamp >= start)
    if end is not None:
        query = query.filter(SensorReading.timestamp < end)

    rows = query.order_by(SensorReading.timestamp).all()

    if not rows:
        return pd.DataFrame(
            columns=[
                "reading_id", "sensor_id", "timestamp",
                "value", "z_score",
            ]
        )

    df = pd.DataFrame(
        rows,
        columns=[
            "reading_id", "sensor_id", "timestamp", "value",
        ],
    )
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value"]).copy()

    if df.empty:
        return df.assign(z_score=pd.Series(dtype=float))

    std = float(df["value"].std())
    if pd.isna(std) or std == 0:
        df["z_score"] = 0.0
        return df.iloc[0:0].copy()

    mean = float(df["value"].mean())
    df["z_score"] = (df["value"] - mean) / std

    return df[df["z_score"].abs() >= ANOMALY_THRESHOLD].copy()


def save_anomalies(
    db: Session,
    anomaly_df: pd.DataFrame,
    metric: str,
):
    if anomaly_df.empty:
        return {"saved_count": 0, "skipped_count": 0}

    saved = 0
    skipped = 0

    for _, row in anomaly_df.iterrows():
        sensor_id = int(row["sensor_id"])
        timestamp = row["timestamp"]

        exists = (
            db.query(Anomaly)
            .filter(
                Anomaly.sensor_id == sensor_id,
                Anomaly.timestamp == timestamp,
                Anomaly.metric == metric,
            )
            .first()
        )

        if exists:
            skipped += 1
            continue

        z_score = float(row["z_score"])
        db.add(
            Anomaly(
                sensor_id=sensor_id,
                timestamp=timestamp,
                metric=metric,
                value=float(row["value"]),
                z_score=z_score,
                severity=calculate_severity(z_score),
                reason=_reason(metric, z_score),
                detected_at=datetime.utcnow(),
            )
        )
        saved += 1

    db.commit()
    return {"saved_count": saved, "skipped_count": skipped}
