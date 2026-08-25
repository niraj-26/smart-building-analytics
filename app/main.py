from fastapi import FastAPI
from sqlalchemy import text

from app.database.connection import engine
from app.routers import anomalies, forecast, sensors
from app.routers.analytics import router as analytics_router

app = FastAPI(
    title="Smart Building Energy & Environment Analytics API",
    description=(
        "REST API for sensor ingestion, energy analytics, "
        "environmental monitoring, occupancy, anomaly detection "
        "and energy forecasting."
    ),
    version="2.0.0",
)

app.include_router(analytics_router)
app.include_router(sensors.router)
app.include_router(anomalies.router)
app.include_router(forecast.router)


@app.get("/")
def root():
    return {
        "message": "Smart Building Analytics API is running",
        "status": "healthy",
        "version": app.version,
    }


@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        return {
            "status": "unhealthy",
            "database": "unavailable",
            "detail": str(exc),
        }
