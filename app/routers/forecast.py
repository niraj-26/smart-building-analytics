from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query

from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.schemas import ForecastComparisonResponse
from app.schemas import ForecastEvaluationResponse
from app.schemas import FeatureModelEvaluationResponse
from app.schemas import FeatureForecastResponse
from app.schemas import ForecastResponse
from app.schemas import ForecastRiskResponse

from app.services.forecast_service import (
    compare_forecast_models,
    evaluate_feature_model,
    evaluate_saved_forecast_model,
    evaluate_forecast_model,
    forecast_energy,
    forecast_energy_with_features,
    get_forecast_with_risk
)


router = APIRouter(
    prefix="/forecast",
    tags=["Forecasting"]
)


@router.get(
    "",
    response_model=ForecastResponse
)
def get_energy_forecast(
    days: int = Query(
        default=7,
        ge=1,
        le=30
    ),
    db: Session = Depends(get_db)
):
    """
    Generate a short-term energy consumption forecast.
    """

    try:

        forecast = forecast_energy(
            db=db,
            days=days
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {
        "forecast_days": days,
        "model": "Linear Regression",
        "forecast": forecast
    }


@router.get(
    "/evaluation",
    response_model=ForecastEvaluationResponse
)
def evaluate_energy_forecast(
    db: Session = Depends(get_db)
):
    """
    Evaluate the Linear Regression forecasting model.
    """

    try:

        evaluation = evaluate_forecast_model(
            db=db
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return evaluation


@router.get(
    "/comparison",
    response_model=ForecastComparisonResponse
)
def compare_models(
    db: Session = Depends(get_db)
):
    """
    Compare the forecasting model
    against a naive baseline.
    """

    try:

        comparison = compare_forecast_models(
            db=db
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return comparison


@router.get(
    "/production-evaluation",
    response_model=FeatureModelEvaluationResponse
)
def evaluate_production_forecast(
    db: Session = Depends(get_db)
):
    """Evaluate the exact persisted production forecasting model."""

    try:
        return evaluate_saved_forecast_model(db=db)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.get(
    "/feature-evaluation",
    response_model=FeatureModelEvaluationResponse
)
def evaluate_feature_forecast(
    db: Session = Depends(get_db)
):
    """
    Evaluate the feature-based energy forecasting model.
    """

    try:

        evaluation = evaluate_feature_model(
            db=db
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return evaluation

@router.get(
    "/feature",
    response_model=FeatureForecastResponse
)
def get_feature_forecast(
    days: int = Query(
        default=7,
        ge=1,
        le=30
    ),
    db: Session = Depends(get_db)
):
    """
    Generate a feature-based energy forecast.

    The model uses environmental,
    occupancy and historical energy features.
    """

    try:

        forecast = forecast_energy_with_features(
            db=db,
            days=days
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {
        "forecast_days": days,
        "model": "Random Forest Energy Forecast Model",
        "features": [
            "temperature",
            "humidity",
            "occupancy",
            "day_of_week",
            "previous_energy_kwh",
            "energy_lag_2",
            "energy_lag_3",
            "rolling_energy_3"
        ],
        "forecast": forecast
    }


@router.get(
    "/risk",
    response_model=ForecastRiskResponse
)
def get_forecast_risk(
    days: int = Query(
        default=7,
        ge=1,
        le=30
    ),
    db: Session = Depends(get_db)
):
    """
    Generate future energy forecast
    with risk classification.
    """

    try:

        result = get_forecast_with_risk(
            db=db,
            days=days
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return result