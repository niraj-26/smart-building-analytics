from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import Anomaly
from app.schemas import AnomalyItem, AnomalyResponse, SavedAnomalyResponse
from app.services.anomaly_service import (
    ANOMALY_THRESHOLD,
    SUPPORTED_METRICS,
    calculate_severity,
    detect_anomalies,
    save_anomalies,
)

router = APIRouter(prefix="/anomalies", tags=["Anomalies"])


def _validate_range(start, end):
    if start is not None and end is not None and start >= end:
        raise HTTPException(400, "Start time must be earlier than end time.")


@router.get("", response_model=AnomalyResponse)
def get_anomalies(
    metric: str = Query(default="power"),
    start: datetime | None = None,
    end: datetime | None = None,
    db: Session = Depends(get_db),
):
    metric = metric.lower().strip()
    if metric not in SUPPORTED_METRICS:
        raise HTTPException(
            400,
            f"Unsupported metric. Choose one of: {', '.join(SUPPORTED_METRICS)}.",
        )
    _validate_range(start, end)

    df = detect_anomalies(db, metric, start, end)

    anomalies = []
    for _, row in df.iterrows():
        z = float(row["z_score"])
        severity = calculate_severity(z)
        anomalies.append(
            {
                "sensor_id": int(row["sensor_id"]),
                "timestamp": row["timestamp"],
                "metric": metric,
                "value": round(float(row["value"]), 2),
                "z_score": round(z, 2),
                "severity": severity,
                "reason": (
                    f"{severity}: "
                    f"{'Value is unusually high.' if z > 0 else 'Value is unusually low.'}"
                ),
            }
        )

    return {
        "metric": metric,
        "threshold": ANOMALY_THRESHOLD,
        "total_anomalies": len(anomalies),
        "anomalies": anomalies,
    }


@router.post("/save")
def detect_and_save_anomalies(
    metric: str = Query(default="power"),
    start: datetime | None = None,
    end: datetime | None = None,
    db: Session = Depends(get_db),
):
    metric = metric.lower().strip()
    if metric not in SUPPORTED_METRICS:
        raise HTTPException(
            400,
            f"Unsupported metric. Choose one of: {', '.join(SUPPORTED_METRICS)}.",
        )
    _validate_range(start, end)

    df = detect_anomalies(db, metric, start, end)
    result = save_anomalies(db, df, metric)

    return {
        "metric": metric,
        "threshold": ANOMALY_THRESHOLD,
        "detected_anomalies": len(df),
        "saved_anomalies": result["saved_count"],
        "skipped_duplicates": result["skipped_count"],
    }


@router.get("/saved", response_model=list[SavedAnomalyResponse])
def get_saved_anomalies(
    metric: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    severity: str | None = None,
    sensor_id: int | None = Query(default=None, ge=1),
    start: datetime | None = None,
    end: datetime | None = None,
    db: Session = Depends(get_db),
):
    _validate_range(start, end)

    query = db.query(Anomaly)

    if metric:
        metric = metric.lower().strip()
        if metric not in SUPPORTED_METRICS:
            raise HTTPException(400, "Unsupported metric.")
        query = query.filter(Anomaly.metric == metric)

    if severity:
        severity = severity.upper()
        if severity not in {"HIGH", "MEDIUM", "NORMAL"}:
            raise HTTPException(
                400,
                "Severity must be HIGH, MEDIUM or NORMAL.",
            )
        query = query.filter(Anomaly.severity == severity)

    if sensor_id:
        query = query.filter(Anomaly.sensor_id == sensor_id)
    if start:
        query = query.filter(Anomaly.timestamp >= start)
    if end:
        query = query.filter(Anomaly.timestamp < end)

    return (
        query
        .order_by(Anomaly.detected_at.desc())
        .limit(limit)
        .all()
    )
