from app.services.anomaly_service import (
    ANOMALY_THRESHOLD,
    calculate_severity,
)


def test_anomaly_threshold():
    assert ANOMALY_THRESHOLD == 2.5


def test_severity():
    assert calculate_severity(1.0) == "NORMAL"
    assert calculate_severity(2.5) == "MEDIUM"
    assert calculate_severity(-2.5) == "MEDIUM"
    assert calculate_severity(3.5) == "HIGH"
    assert calculate_severity(-4.0) == "HIGH"
