from datetime import date, datetime
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class SensorReadingCreate(BaseModel):
    sensor_id: int = Field(..., gt=0)
    timestamp: datetime
    temperature: float = Field(..., ge=-50, le=100)
    humidity: float = Field(..., ge=0, le=100)
    occupancy: int = Field(..., ge=0)
    power_kw: float = Field(..., ge=0)


class SensorReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reading_id: int
    sensor_id: int
    timestamp: datetime
    temperature: float
    humidity: float
    occupancy: int
    power_kw: float


class SensorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sensor_id: int
    sensor_name: str
    sensor_type: str
    zone: str
    building: str


class EnergyMetricsResponse(BaseModel):
    start: datetime
    end: datetime
    reading_count: int
    total_energy_kwh: float
    average_power_kw: float
    peak_power_kw: float
    minimum_power_kw: float


class ComfortSensorMetrics(BaseModel):
    average_temperature: float
    average_humidity: float
    average_occupancy: float
    maximum_occupancy: int
    reading_count: int


class ComfortMetricsResponse(BaseModel):
    date: str
    sensors: dict[str, ComfortSensorMetrics]


class OccupancyMetricsResponse(BaseModel):
    start: datetime
    end: datetime
    reading_count: int
    average_occupancy: float
    peak_occupancy: int
    occupancy_rate_percent: float


class AnomalyItem(BaseModel):
    sensor_id: int
    timestamp: datetime
    metric: str
    value: float
    z_score: float
    severity: str
    reason: str


class AnomalyResponse(BaseModel):
    metric: str
    threshold: float
    total_anomalies: int
    anomalies: list[AnomalyItem]


class SavedAnomalyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    anomaly_id: int
    sensor_id: int
    timestamp: datetime
    metric: str
    value: float
    z_score: float
    severity: str
    reason: str
    detected_at: datetime


class ForecastItem(BaseModel):
    date: date
    predicted_energy_kwh: float


class ForecastResponse(BaseModel):
    forecast_days: int
    model: str
    forecast: list[ForecastItem]


class ForecastEvaluationResponse(BaseModel):
    model: str
    training_days: int
    testing_days: int
    mae_kwh: float
    rmse_kwh: float
    r2_score: float


class ModelEvaluationItem(BaseModel):
    model: str
    training_days: int
    testing_days: int
    mae_kwh: float
    rmse_kwh: float
    r2_score: float


class ForecastComparisonResponse(BaseModel):
    baseline: ModelEvaluationItem
    linear_regression: ModelEvaluationItem
    better_model: str


class FeatureModelEvaluationResponse(BaseModel):
    model: str
    features: list[str]
    training_days: int
    testing_days: int
    mae_kwh: float
    rmse_kwh: float
    r2_score: float


class FeatureForecastItem(BaseModel):
    date: str
    predicted_energy_kwh: float
    temperature: float
    humidity: float
    occupancy: float


class FeatureForecastResponse(BaseModel):
    forecast_days: int
    model: str
    features: list[str]
    forecast: list[FeatureForecastItem]


class AnomalySummary(BaseModel):
    total_anomalies: int
    high_severity: int
    medium_severity: int


class ForecastAlert(BaseModel):
    level: str
    message: str
    high_forecast_risk_days: int
    moderate_forecast_risk_days: int


class ForecastRiskItem(BaseModel):
    date: str
    predicted_energy_kwh: float
    temperature: float
    humidity: float
    occupancy: float
    risk_level: str
    forecast_z_score: float


class ForecastRiskResponse(BaseModel):
    forecast_days: int
    model: str
    historical_average_energy_kwh: float
    historical_std_energy_kwh: float
    anomaly_summary: AnomalySummary
    alert: ForecastAlert
    forecast: List[ForecastRiskItem]


class DataRangeResponse(BaseModel):
    min_timestamp: datetime | None
    max_timestamp: datetime | None
    total_readings: int
    sensor_count: int
