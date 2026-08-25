from datetime import date, datetime, timedelta

from fastapi import APIRouter, HTTPException, Query

from app.schemas import (
    ComfortMetricsResponse,
    DataRangeResponse,
    EnergyMetricsResponse,
    OccupancyMetricsResponse,
)
from app.services.analytics_service import (
    get_analytics_overview,
    get_comfort_analytics,
    get_comfort_metrics,
    get_data_range,
    get_daily_analytics,
    get_energy_metrics,
    get_energy_timeseries,
    get_hourly_analytics,
    get_occupancy_analytics,
    get_occupancy_metrics,
    get_occupancy_timeseries,
    get_sensor_wise_analytics,
)

router = APIRouter(tags=["Analytics"])


@router.get("/metrics/energy", response_model=EnergyMetricsResponse)
def energy_metrics(start: datetime, end: datetime):
    if start >= end:
        raise HTTPException(400, "Start timestamp must be earlier than end timestamp.")
    return get_energy_metrics(start, end)


@router.get("/metrics/energy/timeseries")
def energy_timeseries(start: datetime, end: datetime):
    if start >= end:
        raise HTTPException(400, "Start timestamp must be earlier than end timestamp.")
    return {
        "start": start,
        "end": end,
        "data": get_energy_timeseries(start, end),
    }


@router.get("/metrics/comfort", response_model=ComfortMetricsResponse)
def comfort_metrics(date: date = Query(...)):
    return get_comfort_metrics(date)


@router.get("/metrics/occupancy", response_model=OccupancyMetricsResponse)
def occupancy_metrics(start: datetime, end: datetime):
    if start >= end:
        raise HTTPException(400, "Start timestamp must be earlier than end timestamp.")
    return get_occupancy_metrics(start, end)


@router.get("/metrics/occupancy/timeseries")
def occupancy_timeseries(start: datetime, end: datetime):
    if start >= end:
        raise HTTPException(400, "Start timestamp must be earlier than end timestamp.")
    return {
        "start": start,
        "end": end,
        "data": get_occupancy_timeseries(start, end),
    }


@router.get("/analytics/comfort")
def comfort_analytics(
    days: int | None = Query(default=None, ge=1, le=365)
):
    return get_comfort_analytics(days)


@router.get("/analytics/occupancy")
def occupancy_analytics(
    days: int | None = Query(default=None, ge=1, le=365)
):
    return get_occupancy_analytics(days)


@router.get("/analytics/daily")
def daily_analytics(days: int = Query(default=7, ge=1, le=365)):
    return get_daily_analytics(days)


@router.get("/analytics/hourly")
def hourly_analytics(days: int = Query(default=1, ge=1, le=30)):
    return get_hourly_analytics(days)


@router.get("/analytics/sensors")
def sensor_wise_analytics(
    days: int | None = Query(default=None, ge=1, le=365)
):
    return get_sensor_wise_analytics(days)


@router.get("/analytics/overview")
def analytics_overview():
    return get_analytics_overview()


@router.get("/analytics/data-range", response_model=DataRangeResponse)
def analytics_data_range():
    return get_data_range()
