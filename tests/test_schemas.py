from datetime import datetime

from app.schemas import SensorReadingCreate


def test_sensor_reading_schema():
    reading = SensorReadingCreate(
        sensor_id=1,
        timestamp=datetime(2026, 8, 1, 0, 0),
        temperature=22.0,
        humidity=50.0,
        occupancy=3,
        power_kw=7.2,
    )
    assert reading.sensor_id == 1
    assert reading.occupancy == 3
