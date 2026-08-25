from datetime import timedelta

import os
import joblib
from pathlib import Path
import numpy as np
import pandas as pd

from sqlalchemy.orm import Session

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from sklearn.metrics import r2_score

from app.models import SensorReading, Anomaly



# ============================================================
# FORECAST CONFIGURATION
# ============================================================

MIN_FORECAST_DAYS = 1
MAX_FORECAST_DAYS = 30

HIGH_RISK_Z_SCORE = 3.5
MODERATE_RISK_Z_SCORE = 2.5

MIN_HISTORICAL_DAYS = 12


# ============================================================
# MODEL CONFIGURATION
# ============================================================

EXPECTED_MODEL_FEATURES = [
    "temperature",
    "humidity",
    "occupancy",
    "day_of_week",
    "previous_energy_kwh",
    "energy_lag_2",
    "energy_lag_3",
    "rolling_energy_3"
]

EXPECTED_MODEL_NAME = (
    "Random Forest Energy Forecast Model"
)

EXPECTED_READINGS_PER_SENSOR_PER_DAY = 96
MIN_DAILY_COMPLETENESS = 0.95


# ============================================================
# DATA QUALITY HELPERS
# ============================================================

def _keep_complete_days(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only sufficiently complete 15-minute days.

    A partial current day can badly distort daily energy and make
    a time-series model look inaccurate. With 15-minute readings,
    one sensor should have 96 readings per full day.
    """

    if df.empty:
        return df

    sensor_count = max(
        int(df["sensor_id"].nunique()),
        1
    )

    expected_readings = (
        sensor_count * EXPECTED_READINGS_PER_SENSOR_PER_DAY
    )

    minimum_readings = int(
        np.ceil(
            expected_readings * MIN_DAILY_COMPLETENESS
        )
    )

    daily_counts = (
        df.groupby(df["timestamp"].dt.date)
        .size()
    )

    complete_dates = daily_counts[
        daily_counts >= minimum_readings
    ].index

    return df[
        df["timestamp"].dt.date.isin(complete_dates)
    ].copy()


# ============================================================
# BASIC DAILY ENERGY
# ============================================================

def get_daily_energy(
    db: Session
):
    """
    Retrieve historical sensor readings
    and aggregate them into daily energy consumption.
    """

    rows = (
        db.query(
            SensorReading.sensor_id,
            SensorReading.timestamp,
            SensorReading.power_kw
        )
        .order_by(
            SensorReading.timestamp
        )
        .all()
    )

    if not rows:
        return pd.DataFrame(
            columns=[
                "date",
                "energy_kwh"
            ]
        )

    df = pd.DataFrame(
        rows,
        columns=[
            "sensor_id",
            "timestamp",
            "power_kw"
        ]
    )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"]
    )

    df = _keep_complete_days(df)

    if df.empty:
        return pd.DataFrame(
            columns=["date", "energy_kwh"]
        )

    # Sensor readings are collected every 15 minutes.
    interval_hours = 0.25

    df["energy_kwh"] = (
        df["power_kw"]
        * interval_hours
    )

    df["date"] = (
        df["timestamp"]
        .dt.date
    )

    daily_energy = (
        df.groupby("date")["energy_kwh"]
        .sum()
        .reset_index()
    )

    return daily_energy


# ============================================================
# DAILY FEATURES
# ============================================================

def get_daily_features(
    db: Session
):
    """
    Prepare daily building-level features
    for energy forecasting.

    Features include:

    - temperature
    - humidity
    - occupancy
    - day_of_week
    - previous_energy_kwh
    - energy_lag_2
    - energy_lag_3
    - rolling_energy_3
    """

    rows = (
        db.query(
            SensorReading.sensor_id,
            SensorReading.timestamp,
            SensorReading.power_kw,
            SensorReading.temperature,
            SensorReading.humidity,
            SensorReading.occupancy
        )
        .order_by(
            SensorReading.timestamp
        )
        .all()
    )

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(
        rows,
        columns=[
            "sensor_id",
            "timestamp",
            "power_kw",
            "temperature",
            "humidity",
            "occupancy"
        ]
    )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"]
    )

    df = _keep_complete_days(df)

    if df.empty:
        return pd.DataFrame()

    # 15-minute interval.
    interval_hours = 0.25

    # Convert power into energy.
    df["energy_kwh"] = (
        df["power_kw"]
        * interval_hours
    )

    # Extract date.
    df["date"] = (
        df["timestamp"]
        .dt.date
    )

    # --------------------------------------------------------
    # DAILY AGGREGATION
    # --------------------------------------------------------

    daily = (
        df.groupby("date")
        .agg(
            energy_kwh=(
                "energy_kwh",
                "sum"
            ),
            temperature=(
                "temperature",
                "mean"
            ),
            humidity=(
                "humidity",
                "mean"
            ),
            occupancy=(
                "occupancy",
                "mean"
            )
        )
        .reset_index()
    )

    # Convert date to datetime.
    daily["date"] = pd.to_datetime(
        daily["date"]
    )

    # --------------------------------------------------------
    # CALENDAR FEATURE
    # --------------------------------------------------------

    # Monday = 0
    # Sunday = 6
    daily["day_of_week"] = (
        daily["date"]
        .dt.dayofweek
    )

    # --------------------------------------------------------
    # LAG FEATURES
    # --------------------------------------------------------

    # Previous day energy.
    daily["previous_energy_kwh"] = (
        daily["energy_kwh"]
        .shift(1)
    )

    # Energy from two days ago.
    daily["energy_lag_2"] = (
        daily["energy_kwh"]
        .shift(2)
    )

    # Energy from three days ago.
    daily["energy_lag_3"] = (
        daily["energy_kwh"]
        .shift(3)
    )

    # --------------------------------------------------------
    # ROLLING FEATURE
    # --------------------------------------------------------

    # Previous 3 days average energy.
    #
    # shift(1) is important:
    # today's actual energy must NOT be included.
    daily["rolling_energy_3"] = (
        daily["energy_kwh"]
        .shift(1)
        .rolling(
            window=3
        )
        .mean()
    )

    return daily


# ============================================================
# BASIC TIME-BASED FORECAST
# ============================================================

def forecast_energy(
    db: Session,
    days: int
):
    """
    Forecast future daily energy consumption
    using time-based Linear Regression.
    """

    daily_energy = get_daily_energy(
        db
    )

    if len(daily_energy) < 7:
        raise ValueError(
            "At least 7 days of historical data "
            "are required for forecasting."
        )

    daily_energy["day_index"] = np.arange(
        len(daily_energy)
    )

    X = daily_energy[
        ["day_index"]
    ]

    y = daily_energy[
        "energy_kwh"
    ]

    model = LinearRegression()

    model.fit(
        X,
        y
    )

    last_day_index = (
        daily_energy[
            "day_index"
        ].iloc[-1]
    )

    last_date = pd.to_datetime(
        daily_energy[
            "date"
        ].iloc[-1]
    )

    future_indices = np.arange(
        last_day_index + 1,
        last_day_index + days + 1
    )

    future_predictions = model.predict(
        future_indices.reshape(-1, 1)
    )

    future_predictions = np.maximum(
        future_predictions,
        0
    )

    forecast = []

    for index, prediction in zip(
        future_indices,
        future_predictions
    ):

        forecast_date = (
            last_date
            + timedelta(
                days=int(
                    index - last_day_index
                )
            )
        )

        forecast.append(
            {
                "date": forecast_date.date(),
                "predicted_energy_kwh": round(
                    float(prediction),
                    2
                )
            }
        )

    return forecast


# ============================================================
# BASIC MODEL EVALUATION
# ============================================================

def evaluate_forecast_model(
    db: Session
):
    """
    Evaluate the basic Linear Regression
    forecasting model using chronological
    train/test split.
    """

    daily_energy = get_daily_energy(
        db
    )

    if len(daily_energy) < 10:
        raise ValueError(
            "At least 10 days of historical data "
            "are required for model evaluation."
        )

    daily_energy["day_index"] = np.arange(
        len(daily_energy)
    )

    train_size = int(
        len(daily_energy) * 0.70
    )

    train_data = daily_energy.iloc[
        :train_size
    ]

    test_data = daily_energy.iloc[
        train_size:
    ]

    X_train = train_data[
        ["day_index"]
    ]

    y_train = train_data[
        "energy_kwh"
    ]

    X_test = test_data[
        ["day_index"]
    ]

    y_test = test_data[
        "energy_kwh"
    ]

    model = LinearRegression()

    model.fit(
        X_train,
        y_train
    )

    predictions = model.predict(
        X_test
    )

    predictions = np.maximum(
        predictions,
        0
    )

    mae = mean_absolute_error(
        y_test,
        predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            predictions
        )
    )

    r2 = r2_score(
        y_test,
        predictions
    )

    return {
        "model": "Linear Regression",
        "training_days": len(
            train_data
        ),
        "testing_days": len(
            test_data
        ),
        "mae_kwh": round(
            float(mae),
            2
        ),
        "rmse_kwh": round(
            float(rmse),
            2
        ),
        "r2_score": round(
            float(r2),
            3
        )
    }


# ============================================================
# NAIVE BASELINE
# ============================================================

def evaluate_baseline(
    db: Session
):
    """
    Evaluate a naive persistence baseline.

    Tomorrow's energy prediction =
    today's actual energy.
    """

    daily_energy = get_daily_energy(
        db
    )

    if len(daily_energy) < 10:
        raise ValueError(
            "At least 10 days of historical data "
            "are required for baseline evaluation."
        )

    daily_energy["baseline_prediction"] = (
        daily_energy["energy_kwh"]
        .shift(1)
    )

    evaluation_data = (
        daily_energy.dropna(
            subset=[
                "baseline_prediction"
            ]
        )
    )

    train_size = int(
        len(evaluation_data) * 0.70
    )

    test_data = evaluation_data.iloc[
        train_size:
    ]

    actual = test_data[
        "energy_kwh"
    ]

    predicted = test_data[
        "baseline_prediction"
    ]

    mae = mean_absolute_error(
        actual,
        predicted
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual,
            predicted
        )
    )

    r2 = r2_score(
        actual,
        predicted
    )

    return {
        "model": "Naive Persistence Baseline",
        "training_days": train_size,
        "testing_days": len(
            test_data
        ),
        "mae_kwh": round(
            float(mae),
            2
        ),
        "rmse_kwh": round(
            float(rmse),
            2
        ),
        "r2_score": round(
            float(r2),
            3
        )
    }


# ============================================================
# MODEL COMPARISON
# ============================================================

def compare_forecast_models(
    db: Session
):
    """
    Compare naive baseline with
    basic Linear Regression.
    """

    baseline = evaluate_baseline(
        db
    )

    linear_regression = (
        evaluate_forecast_model(
            db
        )
    )

    if (
        linear_regression["mae_kwh"]
        < baseline["mae_kwh"]
    ):
        better_model = (
            "Linear Regression"
        )
    else:
        better_model = (
            "Naive Persistence Baseline"
        )

    return {
        "baseline": baseline,
        "linear_regression": linear_regression,
        "better_model": better_model
    }


# ============================================================
# IMPROVED FEATURE MODEL EVALUATION
# ============================================================

def evaluate_feature_model(
    db: Session
):
    """
    Evaluate the improved feature-based
    energy forecasting model.

    Features:

    - temperature
    - humidity
    - occupancy
    - day_of_week
    - previous_energy_kwh
    - energy_lag_2
    - energy_lag_3
    - rolling_energy_3
    """

    daily = get_daily_features(
        db
    )

    if len(daily) < 12:
        raise ValueError(
            "At least 12 days of historical data "
            "are required for feature-based evaluation."
        )

    features = [
        "temperature",
        "humidity",
        "occupancy",
        "day_of_week",
        "previous_energy_kwh",
        "energy_lag_2",
        "energy_lag_3",
        "rolling_energy_3"
    ]

    # Remove rows where lag/rolling
    # features are unavailable.
    daily = daily.dropna(
        subset=features
    ).copy()

    if len(daily) < 10:
        raise ValueError(
            "Not enough valid historical data "
            "after feature preparation."
        )

    # Chronological split.
    train_size = int(
        len(daily) * 0.70
    )

    train_data = daily.iloc[
        :train_size
    ]

    test_data = daily.iloc[
        train_size:
    ]

    if test_data.empty:
        raise ValueError(
            "Testing dataset is empty."
        )

    X_train = train_data[
        features
    ]

    y_train = train_data[
        "energy_kwh"
    ]

    X_test = test_data[
        features
    ]

    y_test = test_data[
        "energy_kwh"
    ]

    model = RandomForestRegressor(
        n_estimators=500,
        max_depth=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    model.fit(
        X_train,
        y_train
    )

    predictions = model.predict(
        X_test
    )

    predictions = np.maximum(
        predictions,
        0
    )

    mae = mean_absolute_error(
        y_test,
        predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            predictions
        )
    )

    r2 = r2_score(
        y_test,
        predictions
    )

    return {
        "model": EXPECTED_MODEL_NAME,
        "features": features,
        "training_days": len(
            train_data
        ),
        "testing_days": len(
            test_data
        ),
        "mae_kwh": round(
            float(mae),
            2
        ),
        "rmse_kwh": round(
            float(rmse),
            2
        ),
        "r2_score": round(
            float(r2),
            3
        )
    }


# ============================================================
# FUTURE FEATURES
# ============================================================

def get_future_features(
    daily: pd.DataFrame,
    days: int
):
    """
    Estimate future environmental features
    using historical day-of-week patterns.
    """

    if daily.empty:
        raise ValueError(
            "No historical data available."
        )

    last_date = daily[
        "date"
    ].max()

    future_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=1),
        periods=days,
        freq="D"
    )

    future = pd.DataFrame(
        {
            "date": future_dates
        }
    )

    future["day_of_week"] = (
        future["date"]
        .dt.dayofweek
    )

    weekday_profiles = (
        daily.groupby(
            "day_of_week"
        )
        .agg(
            temperature=(
                "temperature",
                "mean"
            ),
            humidity=(
                "humidity",
                "mean"
            ),
            occupancy=(
                "occupancy",
                "mean"
            )
        )
    )

    future["temperature"] = (
        future["day_of_week"]
        .map(
            weekday_profiles[
                "temperature"
            ]
        )
    )

    future["humidity"] = (
        future["day_of_week"]
        .map(
            weekday_profiles[
                "humidity"
            ]
        )
    )

    future["occupancy"] = (
        future["day_of_week"]
        .map(
            weekday_profiles[
                "occupancy"
            ]
        )
    )

    # Fallback in case a weekday
    # does not exist in historical data.
    future["temperature"] = (
        future["temperature"]
        .fillna(
            daily["temperature"].mean()
        )
    )

    future["humidity"] = (
        future["humidity"]
        .fillna(
            daily["humidity"].mean()
        )
    )

    future["occupancy"] = (
        future["occupancy"]
        .fillna(
            daily["occupancy"].mean()
        )
    )

    return future


# ============================================================
# FEATURE-BASED FORECAST
# ============================================================

def forecast_energy_with_features(
    db: Session,
    days: int = 7
):
    """
    Generate future energy forecasts using
    the persisted improved feature-based model.
    """

    if (
        days < MIN_FORECAST_DAYS
        or days > MAX_FORECAST_DAYS
    ):
        raise ValueError(
            f"Forecast days must be between "
            f"{MIN_FORECAST_DAYS} and "
            f"{MAX_FORECAST_DAYS}."
        )

    daily = get_daily_features(
        db
    )

    if len(daily) < MIN_HISTORICAL_DAYS:
        raise ValueError(
            f"At least {MIN_HISTORICAL_DAYS} days "
            f"of historical data are required "
            f"for forecasting."
        )

    model_package = load_forecast_model()

    model = model_package[
        "model"
    ]

    features = model_package[
        "features"
    ]

    future = get_future_features(
        daily,
        days
    )

    forecasts = []

    # History of energy values.
    energy_history = list(
        daily["energy_kwh"]
        .dropna()
        .astype(float)
    )

    for _, row in future.iterrows():

        if len(energy_history) < 3:
            raise ValueError(
                "Not enough historical energy "
                "values for lag features."
            )

        previous_energy = (
            energy_history[-1]
        )

        energy_lag_2 = (
            energy_history[-2]
        )

        energy_lag_3 = (
            energy_history[-3]
        )

        rolling_energy_3 = (
            np.mean(
                energy_history[-3:]
            )
        )

        X_future = pd.DataFrame(
            [
                {
                    "temperature": (
                        row["temperature"]
                    ),
                    "humidity": (
                        row["humidity"]
                    ),
                    "occupancy": (
                        row["occupancy"]
                    ),
                    "day_of_week": (
                        row["day_of_week"]
                    ),
                    "previous_energy_kwh": (
                        previous_energy
                    ),
                    "energy_lag_2": (
                        energy_lag_2
                    ),
                    "energy_lag_3": (
                        energy_lag_3
                    ),
                    "rolling_energy_3": (
                        rolling_energy_3
                    )
                }
            ]
        )

        # Ensure exact feature order.
        X_future = X_future[
            features
        ]

        prediction = model.predict(
            X_future
        )[0]

        prediction = max(
            float(prediction),
            0
        )

        prediction = round(
            prediction,
            2
        )

        forecasts.append(
            {
                "date": (
                    row["date"]
                    .date()
                    .isoformat()
                ),
                "predicted_energy_kwh": (
                    prediction
                ),
                "temperature": round(
                    float(
                        row["temperature"]
                    ),
                    2
                ),
                "humidity": round(
                    float(
                        row["humidity"]
                    ),
                    2
                ),
                "occupancy": round(
                    float(
                        row["occupancy"]
                    ),
                    2
                )
            }
        )

        # Use predicted value as the
        # previous energy for next day.
        energy_history.append(
            prediction
        )

    return forecasts


def evaluate_saved_forecast_model(
    db: Session
):
    """Evaluate the exact persisted production forecasting model."""

    daily = get_daily_features(db)

    if len(daily) < MIN_HISTORICAL_DAYS:
        raise ValueError(
            f"At least {MIN_HISTORICAL_DAYS} complete historical days "
            "are required for production model evaluation."
        )

    model_package = load_forecast_model()
    features = model_package["features"]

    evaluation_data = daily.dropna(
        subset=features
    ).copy()

    if len(evaluation_data) < 10:
        raise ValueError(
            "Not enough valid historical data after feature preparation."
        )

    train_size = int(len(evaluation_data) * 0.70)
    train_data = evaluation_data.iloc[:train_size]
    test_data = evaluation_data.iloc[train_size:]

    if test_data.empty:
        raise ValueError("Testing dataset is empty.")

    # Train a fresh copy only on the training window.
    # The persisted production model is trained on all data and must
    # not be used to calculate a held-out R² score because that would
    # leak test information into the evaluation.
    evaluation_model = RandomForestRegressor(
        n_estimators=500,
        max_depth=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    evaluation_model.fit(
        train_data[features],
        train_data["energy_kwh"]
    )

    predictions = np.maximum(
        evaluation_model.predict(test_data[features]),
        0
    )
    actual = test_data["energy_kwh"]

    mae = mean_absolute_error(actual, predictions)
    rmse = np.sqrt(mean_squared_error(actual, predictions))
    r2 = r2_score(actual, predictions)

    return {
        "model": model_package.get(
            "model_name",
            EXPECTED_MODEL_NAME
        ),
        "features": features,
        "training_days": len(train_data),
        "testing_days": len(test_data),
        "mae_kwh": round(float(mae), 2),
        "rmse_kwh": round(float(rmse), 2),
        "r2_score": round(float(r2), 3)
    }


# ============================================================
# MODEL PATH
# ============================================================

MODEL_PATH = str(
    Path(__file__).resolve().parents[2]
    / "models"
    / "energy_forecast_model.joblib"
)


# ============================================================
# LOAD SAVED MODEL
# ============================================================

def load_forecast_model():
    """
    Load and validate the previously trained
    forecasting model.
    """

    if not os.path.exists(
        MODEL_PATH
    ):
        raise FileNotFoundError(
            "Forecast model not found. "
            "Run: "
            "python -m etl.train_forecast_model"
        )

    model_package = joblib.load(
        MODEL_PATH
    )

    # --------------------------------------------------------
    # Validate model package structure
    # --------------------------------------------------------

    if not isinstance(
        model_package,
        dict
    ):
        raise ValueError(
            "Invalid forecast model package."
        )

    # --------------------------------------------------------
    # Validate required keys
    # --------------------------------------------------------

    required_keys = [
        "model",
        "features"
    ]

    for key in required_keys:

        if key not in model_package:
            raise ValueError(
                f"Forecast model package is missing "
                f"required key: '{key}'."
            )

    # --------------------------------------------------------
    # Validate feature compatibility
    # --------------------------------------------------------

    saved_features = (
        model_package["features"]
    )

    if saved_features != EXPECTED_MODEL_FEATURES:

        raise ValueError(
            "Forecast model features do not match "
            "the current forecasting pipeline. "
            "Retrain the forecast model."
        )

    # --------------------------------------------------------
    # Validate model name
    # --------------------------------------------------------

    model_name = model_package.get(
        "model_name"
    )

    if model_name is not None:

        if model_name != EXPECTED_MODEL_NAME:

            raise ValueError(
                "Forecast model version/name does not "
                "match the current forecasting pipeline. "
                "Retrain the forecast model."
            )

    return model_package

# ============================================================
# FORECAST + ANOMALY INTEGRATION
# ============================================================

def get_forecast_with_risk(
    db: Session,
    days: int = 7
):
    """
    Generate future energy forecast and combine it
    with historical power anomaly information.

    Forecast risk is calculated from historical
    energy behaviour.

    Historical anomaly information is also returned
    so that forecast and anomaly analytics can be
    viewed together.
    """

    # --------------------------------------------------------
    # 1. Generate future forecast
    # --------------------------------------------------------

    model_package = load_forecast_model()

    model_name = model_package.get(
        "model_name",
        "Improved Feature-Based Linear Regression"
    )

    forecast = forecast_energy_with_features(
        db=db,
        days=days
    )

    if not forecast:
        return {
            "forecast_days": days,
            "model": model_name,
            "historical_average_energy_kwh": 0,
            "historical_std_energy_kwh": 0,

            "anomaly_summary": {
                "total_anomalies": 0,
                "high_severity": 0,
                "medium_severity": 0
            },

            "alert": {
                "level": "NORMAL",
                "message": (
                    "No forecast or anomaly risk "
                    "was detected."
                ),
                "high_forecast_risk_days": 0,
                "moderate_forecast_risk_days": 0
            },

            "forecast": []
        }

    # --------------------------------------------------------
    # 2. Historical daily energy
    # --------------------------------------------------------

    daily = get_daily_energy(
        db
    )

    if daily.empty:
        raise ValueError(
            "No historical energy data available."
        )

    historical_energy = (
        daily["energy_kwh"]
        .dropna()
        .astype(float)
    )

    if historical_energy.empty:
        raise ValueError(
            "Historical energy values are unavailable."
        )

    # --------------------------------------------------------
    # 3. Historical statistics
    # --------------------------------------------------------

    mean_energy = (
        historical_energy.mean()
    )

    std_energy = (
        historical_energy.std()
    )

    if (
        pd.isna(std_energy)
        or std_energy == 0
    ):
        std_energy = 1.0

    # --------------------------------------------------------
    # 4. Read saved anomalies
    # --------------------------------------------------------

    anomaly_rows = (
        db.query(
            Anomaly
        )
        .filter(
            Anomaly.metric == "power"
        )
        .all()
    )

    total_anomalies = len(
        anomaly_rows
    )

    high_severity = sum(
        1
        for anomaly in anomaly_rows
        if anomaly.severity == "HIGH"
    )

    medium_severity = sum(
        1
        for anomaly in anomaly_rows
        if anomaly.severity == "MEDIUM"
    )

    # --------------------------------------------------------
    # 5. Forecast risk
    # --------------------------------------------------------

    for item in forecast:

        predicted_energy = float(
            item[
                "predicted_energy_kwh"
            ]
        )

        z_score = (
            predicted_energy
            - mean_energy
        ) / std_energy

        absolute_z = abs(
            z_score
        )

        if absolute_z >= HIGH_RISK_Z_SCORE:

            risk_level = "HIGH"

        elif absolute_z >= MODERATE_RISK_Z_SCORE:

            risk_level = "MODERATE"

        else:

            risk_level = "NORMAL"

        item["risk_level"] = (
            risk_level
        )

        item["forecast_z_score"] = round(
            float(z_score),
            2
        )

        # --------------------------------------------------------
    # 6. Final combined alert logic
    # --------------------------------------------------------

    high_forecast_risk = sum(
        1
        for item in forecast
        if item["risk_level"] == "HIGH"
    )

    moderate_forecast_risk = sum(
        1
        for item in forecast
        if item["risk_level"] == "MODERATE"
    )

    # --------------------------------------------------------
    # Determine final alert level
    # --------------------------------------------------------

    if (
        high_severity > 0
        or high_forecast_risk > 0
    ):

        alert_level = "CRITICAL"

        alert_message = (
            f"Critical energy risk detected. "
            f"Historical high-severity anomalies: "
            f"{high_severity}. "
            f"High-risk forecast days: "
            f"{high_forecast_risk}."
        )

    elif (
        medium_severity > 0
        or moderate_forecast_risk > 0
    ):

        alert_level = "WARNING"

        alert_message = (
            f"Elevated energy risk detected. "
            f"Historical medium-severity anomalies: "
            f"{medium_severity}. "
            f"Moderate-risk forecast days: "
            f"{moderate_forecast_risk}."
        )

    else:

        alert_level = "NORMAL"

        alert_message = (
            "Energy consumption is within "
            "the expected historical range."
        )



    return {
    "forecast_days": days,

    "model": model_name,

    "historical_average_energy_kwh": round(
        float(mean_energy),
        2
    ),

    "historical_std_energy_kwh": round(
        float(std_energy),
        2
    ),

    "anomaly_summary": {
        "total_anomalies": (
            total_anomalies
        ),
        "high_severity": (
            high_severity
        ),
        "medium_severity": (
            medium_severity
        )
    },

    "alert": {
        "level": alert_level,
        "message": alert_message,
        "high_forecast_risk_days": (
            high_forecast_risk
        ),
        "moderate_forecast_risk_days": (
            moderate_forecast_risk
        )
    },

    "forecast": forecast
}