from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import Sensor, SensorReading
from app.schemas import (
    SensorReadingCreate,
    SensorReadingResponse,
    SensorResponse,
)

router = APIRouter(prefix="/sensors", tags=["Sensors"])


@router.get("", response_model=List[SensorResponse])
def get_sensors(db: Session = Depends(get_db)):
    return db.query(Sensor).order_by(Sensor.sensor_id).all()


@router.get("/{sensor_id}", response_model=SensorResponse)
def get_sensor(sensor_id: int, db: Session = Depends(get_db)):
    sensor = (
        db.query(Sensor)
        .filter(Sensor.sensor_id == sensor_id)
        .first()
    )
    if sensor is None:
        raise HTTPException(404, "Sensor not found")
    return sensor


@router.post(
    "/data",
    response_model=SensorReadingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_sensor_reading(
    reading: SensorReadingCreate,
    db: Session = Depends(get_db),
):
    sensor = (
        db.query(Sensor)
        .filter(Sensor.sensor_id == reading.sensor_id)
        .first()
    )
    if sensor is None:
        raise HTTPException(
            404,
            f"Sensor {reading.sensor_id} is not registered.",
        )

    db_reading = SensorReading(**reading.model_dump())
    db.add(db_reading)

    try:
        db.commit()
        db.refresh(db_reading)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "A reading for this sensor and timestamp already exists.",
        )

    return db_reading
