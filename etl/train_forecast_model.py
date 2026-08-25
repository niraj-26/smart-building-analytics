"""
Energy Forecast Model Training Pipeline

Purpose:
--------
Train and save the improved feature-based
energy forecasting model.

Pipeline:

Historical Data
        ↓
Daily Feature Preparation
        ↓
Lag + Rolling Features
        ↓
Chronological Train/Test Split
        ↓
Model Evaluation
        ↓
Final Model Training
        ↓
Save Model
"""

import os
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np

from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from app.database.connection import SessionLocal

from app.services.forecast_service import (
    get_daily_features
)


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODEL_DIR / "energy_forecast_model.joblib"


# ============================================================
# FEATURES
# ============================================================

FEATURES = [
    "temperature",
    "humidity",
    "occupancy",
    "day_of_week",
    "previous_energy_kwh",
    "energy_lag_2",
    "energy_lag_3",
    "rolling_energy_3"
]


TARGET = "energy_kwh"


# ============================================================
# TRAIN MODEL
# ============================================================

def train_model():

    db = SessionLocal()

    try:

        print("=" * 60)
        print(
            "IMPROVED ENERGY FORECAST "
            "MODEL TRAINING"
        )
        print("=" * 60)

        # ----------------------------------------------------
        # 1. LOAD DATA
        # ----------------------------------------------------

        print(
            "\n[1/7] Loading historical "
            "building data..."
        )

        daily = get_daily_features(
            db
        )

        if daily.empty:
            raise ValueError(
                "No historical data available."
            )

        daily = daily.sort_values(
            "date"
        ).reset_index(
            drop=True
        )

        print(
            f"Total historical days: "
            f"{len(daily)}"
        )

        # ----------------------------------------------------
        # 2. PREPARE FEATURES
        # ----------------------------------------------------

        print(
            "\n[2/7] Preparing improved "
            "features..."
        )

        training_data = daily.dropna(
            subset=FEATURES
        ).copy()

        if len(training_data) < 12:
            raise ValueError(
                "At least 12 valid days are "
                "required for training."
            )

        print(
            f"Valid training days: "
            f"{len(training_data)}"
        )

        # ----------------------------------------------------
        # 3. TRAIN / TEST SPLIT
        # ----------------------------------------------------

        print(
            "\n[3/7] Creating chronological "
            "train/test split..."
        )

        train_size = int(
            len(training_data) * 0.70
        )

        train_data = (
            training_data.iloc[
                :train_size
            ]
        )

        test_data = (
            training_data.iloc[
                train_size:
            ]
        )

        if test_data.empty:
            raise ValueError(
                "Testing dataset is empty."
            )

        print(
            f"Training days: "
            f"{len(train_data)}"
        )

        print(
            f"Testing days: "
            f"{len(test_data)}"
        )

        # ----------------------------------------------------
        # 4. TRAIN EVALUATION MODEL
        # ----------------------------------------------------

        print(
            "\n[4/7] Training improved "
            "Linear Regression model..."
        )

        X_train = train_data[
            FEATURES
        ]

        y_train = train_data[
            TARGET
        ]

        X_test = test_data[
            FEATURES
        ]

        y_test = test_data[
            TARGET
        ]

        evaluation_model = RandomForestRegressor(
            n_estimators=500,
            max_depth=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )

        evaluation_model.fit(
            X_train,
            y_train
        )

        test_predictions = (
            evaluation_model.predict(
                X_test
            )
        )

        test_predictions = np.maximum(
            test_predictions,
            0
        )

        # ----------------------------------------------------
        # 5. EVALUATION
        # ----------------------------------------------------

        print(
            "\n[5/7] Evaluating improved model..."
        )

        mae = mean_absolute_error(
            y_test,
            test_predictions
        )

        rmse = np.sqrt(
            mean_squared_error(
                y_test,
                test_predictions
            )
        )

        r2 = r2_score(
            y_test,
            test_predictions
        )

        print(
            f"Test MAE  : "
            f"{mae:.2f} kWh"
        )

        print(
            f"Test RMSE : "
            f"{rmse:.2f} kWh"
        )

        print(
            f"Test R²   : "
            f"{r2:.3f}"
        )

        # ----------------------------------------------------
        # 6. FINAL MODEL
        # ----------------------------------------------------

        print(
            "\n[6/7] Training final model "
            "using all valid data..."
        )

        X_all = training_data[
            FEATURES
        ]

        y_all = training_data[
            TARGET
        ]

        final_model = RandomForestRegressor(
            n_estimators=500,
            max_depth=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )

        final_model.fit(
            X_all,
            y_all
        )

        print(
            "Final model trained successfully."
        )

        # ----------------------------------------------------
        # 7. SAVE MODEL
        # ----------------------------------------------------

        print(
            "\n[7/7] Saving improved model..."
        )

        os.makedirs(
            MODEL_DIR,
            exist_ok=True
        )

        model_package = {
            "model": final_model,

            "features": FEATURES,

            "target": TARGET,

            "model_name": (
                "Random Forest Energy Forecast Model"
            ),

            "training_rows": (
                len(training_data)
            ),

            "training_days": (
                len(training_data)
            ),

            "testing_days": (
                len(test_data)
            ),

            "evaluation": {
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
            },

            "features_description": {
                "previous_energy_kwh":
                    "Previous day's energy",

                "energy_lag_2":
                    "Energy from two days ago",

                "energy_lag_3":
                    "Energy from three days ago",

                "rolling_energy_3":
                    "Average energy of previous "
                    "three days"
            },

            "trained_at": (
                datetime.now(
                    timezone.utc
                ).isoformat()
            )
        }

        joblib.dump(
            model_package,
            MODEL_PATH
        )

        print(
            "\nModel saved successfully."
        )

        print(
            f"Model path: "
            f"{MODEL_PATH}"
        )

        print("\nModel Summary")
        print("-" * 40)

        print(
            "Model       : "
            f"{model_package['model_name']}"
        )

        print(
            "Features    : "
            f"{', '.join(FEATURES)}"
        )

        print(
            f"Training    : "
            f"{len(training_data)} valid days"
        )

        print(
            f"Test MAE    : "
            f"{mae:.2f} kWh"
        )

        print(
            f"Test RMSE   : "
            f"{rmse:.2f} kWh"
        )

        print(
            f"Test R²     : "
            f"{r2:.3f}"
        )

        print("=" * 60)
        print(
            "IMPROVED MODEL TRAINING COMPLETED"
        )
        print("=" * 60)

    finally:

        db.close()


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":

    train_model()