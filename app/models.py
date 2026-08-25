from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Sensor(Base):
    __tablename__ = "sensors"

    sensor_id = Column(Integer, primary_key=True, index=True)
    sensor_name = Column(String(100), nullable=False)
    sensor_type = Column(String(50), nullable=False)
    zone = Column(String(100), nullable=False)
    building = Column(String(100), nullable=False)


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    reading_id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(
        Integer,
        ForeignKey("sensors.sensor_id"),
        nullable=False,
        index=True,
    )
    timestamp = Column(DateTime, nullable=False, index=True)
    temperature = Column(Float, nullable=True)
    humidity = Column(Float, nullable=True)
    occupancy = Column(Integer, nullable=True)
    power_kw = Column(Float, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "sensor_id",
            "timestamp",
            name="uq_sensor_timestamp",
        ),
        Index(
            "idx_sensor_readings_sensor_timestamp",
            "sensor_id",
            "timestamp",
        ),
    )


class Anomaly(Base):
    __tablename__ = "anomalies"

    anomaly_id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(
        Integer,
        ForeignKey("sensors.sensor_id"),
        nullable=False,
        index=True,
    )
    timestamp = Column(DateTime, nullable=False, index=True)
    metric = Column(String(50), nullable=False)
    value = Column(Float, nullable=False)
    z_score = Column(Float, nullable=False)
    severity = Column(String(20), nullable=False)
    reason = Column(Text, nullable=False)
    detected_at = Column(DateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "sensor_id",
            "timestamp",
            "metric",
            name="uq_anomaly_sensor_timestamp_metric",
        ),
        Index(
            "idx_anomalies_metric_timestamp",
            "metric",
            "timestamp",
        ),
    )
