# Smart Building Analytics Platform

An end-to-end **Smart Building Energy & Environment Analytics Platform** for ingesting sensor data, processing it through an incremental ETL pipeline, storing it in PostgreSQL, exposing analytics through FastAPI, detecting energy anomalies, forecasting future energy demand with machine learning, and presenting operational insights through a Streamlit dashboard.

The project is containerized with Docker Compose and designed as a portfolio-ready data engineering + analytics + ML system.

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Objectives](#objectives)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Data Model](#data-model)
- [ETL Pipeline](#etl-pipeline)
- [Analytics APIs](#analytics-apis)
- [Anomaly Detection](#anomaly-detection)
- [Energy Forecasting](#energy-forecasting)
- [Dashboard](#dashboard)
- [Docker Architecture](#docker-architecture)
- [Performance Validation](#performance-validation)
- [Validated Results](#validated-results)
- [Environment Variables](#environment-variables)
- [Local Development](#local-development)
- [Docker Deployment](#docker-deployment)
- [API Examples](#api-examples)
- [ETL Reliability](#etl-reliability)
- [Testing & Validation](#testing--validation)
- [AWS Production Roadmap](#aws-production-roadmap)
- [Future Cloud Architecture](#future-cloud-architecture)
- [Engineering Notes](#engineering-notes)
- [License](#license)

---

## Overview

Commercial buildings generate operational data from energy meters, environmental sensors, and occupancy detectors. Without centralized analytics, facility teams may struggle to identify inefficient energy usage, abnormal behavior, comfort issues, and future demand.

This platform converts sensor readings into actionable analytics through a complete pipeline:

```text
Raw Sensor Data
      |
      v
Incremental ETL
      |
      +-- Cleaning
      +-- Validation
      +-- Deduplication
      +-- Watermarking
      |
      v
PostgreSQL
      |
      +-------------------+-------------------+
      |                   |                   |
      v                   v                   v
 FastAPI            ML Forecasting      Anomaly Detection
      |                   |                   |
      +-------------------+-------------------+
                          |
                          v
                 Streamlit Dashboard
```

---

## Problem Statement

Many commercial buildings use energy inefficiently and lack centralized monitoring of environmental and occupancy conditions.

The platform addresses this by providing:

- Energy consumption analytics
- Environmental monitoring
- Occupancy analytics
- Time-series analysis
- Automated anomaly detection
- Future energy demand forecasting
- Incremental ETL processing
- REST APIs
- Interactive dashboards
- Containerized deployment

---

## Objectives

1. Build a reliable sensor-data ingestion and ETL workflow.
2. Clean and validate raw building sensor data.
3. Prevent duplicate database records.
4. Support incremental processing using a timestamp watermark.
5. Store time-series operational data in PostgreSQL.
6. Provide reusable analytics through REST APIs.
7. Detect unusual energy behavior using statistical anomaly detection.
8. Forecast future building energy demand using machine learning.
9. Provide an interactive Streamlit dashboard.
10. Containerize the complete application with Docker Compose.
11. Validate database performance with indexed queries.
12. Prepare the platform for AWS deployment.

---

# Key Features

### Data Engineering

- CSV sensor-data ingestion
- Incremental ETL
- Timestamp watermarking
- Data cleaning and validation
- Duplicate protection
- PostgreSQL loading
- Processed-data export
- Database conflict handling

### Analytics

- Energy consumption metrics
- Average, minimum and peak power
- Energy time series
- Temperature and humidity analytics
- Occupancy analytics
- Daily analytics
- Hourly analytics
- Sensor-wise analytics
- Data-range reporting

### Machine Learning

- Feature-based energy forecasting
- Lag features
- Rolling energy features
- Historical energy features
- Chronological train/test split
- MAE, RMSE and R² evaluation
- Persisted Joblib model
- Forecast/anomaly risk integration

### Anomaly Detection

- Statistical power anomaly detection
- Configurable z-score threshold
- Severity classification
- Historical anomaly persistence
- Duplicate-safe anomaly storage
- Dashboard visualization

### Application

- FastAPI REST backend
- Swagger/OpenAPI
- Streamlit dashboard
- Docker Compose
- PostgreSQL 16
- Health checks
- Service dependency management

---

# Architecture

## High-Level Architecture

```text
                    SMART BUILDING ANALYTICS PLATFORM

┌─────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES                            │
│                                                                 │
│ Energy Meter   Temperature/Humidity   Occupancy Sensors        │
│      │                 │                    │                  │
│      └─────────────────┼────────────────────┘                  │
│                        ▼                                       │
│              Synthetic Sensor Dataset                          │
└────────────────────────┼────────────────────────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                         ETL LAYER                               │
│                                                                 │
│ Extract → Incremental Filter → Clean → Validate → Load        │
│                              │                                  │
│                         ETL Watermark                           │
└────────────────────────┼────────────────────────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                       PostgreSQL                                │
│                                                                 │
│  sensors       sensor_readings       anomalies                  │
│                                                                 │
│  Unique(sensor_id, timestamp) + timestamp index                 │
└───────────────┬──────────────────────┬──────────────────────────┘
                │                      │
                ▼                      ▼
       ┌────────────────┐     ┌─────────────────────┐
       │    FastAPI     │     │   ML / Analytics    │
       │   REST APIs    │     │                     │
       │                │     │ Forecasting         │
       │ Energy         │     │ Anomaly Detection   │
       │ Comfort        │     │ Aggregations        │
       │ Occupancy      │     └──────────┬──────────┘
       │ Sensors        │                │
       └────────┬───────┘                │
                └──────────────┬─────────┘
                               ▼
                    ┌─────────────────────┐
                    │ Streamlit Dashboard │
                    │                     │
                    │ Energy              │
                    │ Comfort             │
                    │ Occupancy           │
                    │ Forecast            │
                    │ Anomalies            │
                    └─────────────────────┘
```

### Architecture Flow

```text
Raw Data
   ↓
Extract
   ↓
Incremental Filter
   ↓
Clean
   ↓
Validate
   ↓
PostgreSQL
   ↓
┌──────────────┬───────────────┬───────────────┐
│              │               │               │
▼              ▼               ▼               ▼
Energy      Comfort        Occupancy       Anomaly
Analytics   Analytics      Analytics       Detection
│              │               │               │
└──────────────┴───────────────┴───────────────┘
                         ↓
                  Energy Forecast
                         ↓
                 Streamlit Dashboard
```

---

# Technology Stack

| Layer | Technology |
|---|---|
| Language | Python |
| API | FastAPI |
| API Server | Uvicorn |
| Database | PostgreSQL 16 |
| Database Access | SQLAlchemy |
| Data Processing | Pandas |
| Machine Learning | Scikit-learn |
| Model Persistence | Joblib |
| Visualization | Plotly |
| Dashboard | Streamlit |
| Containerization | Docker |
| Orchestration | Docker Compose |
| Database Driver | psycopg2 |
| Validation | Pydantic / application validation |
| Testing | Pytest |

---

# Project Structure

```text
smart-building-analytics/
│
├── app/
│   ├── database/
│   │   └── connection.py
│   ├── models/
│   │   └── ...
│   ├── routers/
│   │   ├── analytics.py
│   │   ├── anomalies.py
│   │   ├── forecast.py
│   │   └── sensors.py
│   ├── services/
│   │   ├── analytics_service.py
│   │   ├── anomaly_service.py
│   │   └── ...
│   ├── schemas.py
│   └── main.py
│
├── dashboard/
│   └── app.py
│
├── etl/
│   ├── load_data.py
│   ├── load_to_database.py
│   ├── pipeline.py
│   ├── state_manager.py
│   └── train_forecast_model.py
│
├── data/
│   ├── synthetic/
│   │   └── synthetic_sensor_data.csv
│   └── processed/
│       └── cleaned_sensor_data.csv
│
├── models/
│   └── energy_forecast_model.joblib
│
├── state/
│   └── etl_state.json
│
├── sql/
│   └── schema.sql
│
├── performance/
│   └── database_benchmark.md
│
├── scheduler/
│   └── ...
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

# Data Model

The PostgreSQL database currently contains three primary tables:

```text
sensors
sensor_readings
anomalies
```

## sensors

Stores sensor metadata:

- Sensor ID
- Sensor name
- Sensor type
- Zone
- Building

Current sensor example:

```text
Sensor ID: 1
Name: Main Building Sensor
Type: Environmental + Energy
Zone: Zone A
Building: Smart Building
```

## sensor_readings

Stores timestamped sensor observations:

| Column | Description |
|---|---|
| sensor_id | Sensor identifier |
| timestamp | Reading timestamp |
| temperature | Temperature in °C |
| humidity | Relative humidity (%) |
| occupancy | Occupancy count |
| power_kw | Power demand in kW |

## anomalies

Stores detected abnormal readings:

- Sensor ID
- Timestamp
- Metric
- Value
- Z-score
- Severity
- Detection timestamp

---

# ETL Pipeline

The ETL pipeline uses six stages:

```text
[1] Extract
     ↓
[2] Incremental Filter
     ↓
[3] Clean
     ↓
[4] Validate
     ↓
[5] Save Processed Data
     ↓
[6] Load PostgreSQL
     ↓
Update Watermark
```

## Extract

Reads:

```text
data/synthetic/synthetic_sensor_data.csv
```

## Incremental Filtering

The ETL state is stored in:

```text
state/etl_state.json
```

Example:

```json
{
    "last_processed_timestamp": "2026-08-31T02:45:00"
}
```

Only records satisfying:

```text
timestamp > last_processed_timestamp
```

are processed on subsequent runs.

## Cleaning

The pipeline:

- Converts timestamps to datetime.
- Removes invalid timestamps.
- Removes duplicate sensor/timestamp readings.
- Removes negative power values.
- Validates temperature.
- Validates humidity.

## Validation

The pipeline reports:

- Total rows
- Missing values
- Duplicate rows
- Power range
- Temperature range
- Humidity range

## Database Loading

Sensor readings use:

```text
(sensor_id, timestamp)
```

as the uniqueness boundary.

PostgreSQL conflict handling prevents duplicate insertion.

---

# Analytics APIs

The FastAPI backend exposes:

| Endpoint | Purpose |
|---|---|
| `GET /` | API status |
| `GET /health` | Health/database check |
| `GET /sensors` | Sensor metadata |
| `GET /metrics/energy` | Energy summary |
| `GET /metrics/energy/timeseries` | Energy time series |
| `GET /metrics/comfort` | Comfort metrics |
| `GET /metrics/occupancy` | Occupancy summary |
| `GET /metrics/occupancy/timeseries` | Occupancy time series |
| `GET /analytics/comfort` | Comfort analytics |
| `GET /analytics/occupancy` | Occupancy analytics |
| `GET /analytics/daily` | Daily analytics |
| `GET /analytics/hourly` | Hourly analytics |
| `GET /analytics/sensors` | Sensor-wise analytics |
| `GET /analytics/overview` | Analytics overview |
| `GET /analytics/data-range` | Available data range |
| `GET /anomalies` | Detect anomalies |
| `POST /anomalies/save` | Save detected anomalies |
| `GET /anomalies/saved` | Retrieve saved anomalies |
| `GET /forecast` | Energy forecast |

---

# Anomaly Detection

The platform detects unusual power behavior using a z-score threshold.

Current threshold:

```text
2.5
```

Example:

```json
{
  "sensor_id": 1,
  "timestamp": "2026-08-03T15:15:00",
  "metric": "power",
  "value": 12.14,
  "z_score": 2.63,
  "severity": "MEDIUM"
}
```

Detected anomalies can be persisted with:

```http
POST /anomalies/save
```

The dashboard provides:

- Total anomalies
- Detection threshold
- Selected metric
- Saved anomalies
- Severity distribution

---

# Energy Forecasting

The forecasting pipeline trains a feature-based model on historical building data.

## Features

```text
temperature
humidity
occupancy
day_of_week
previous_energy_kwh
energy_lag_2
energy_lag_3
rolling_energy_3
```

## Training Strategy

A chronological train/test split is used to preserve the time-series ordering.

```text
30 historical days
        ↓
27 valid training days
        ↓
18 training days + 9 testing days
        ↓
Model evaluation
        ↓
Final model
        ↓
models/energy_forecast_model.joblib
```

## Validated Results

| Metric | Result |
|---|---:|
| Historical days | 30 |
| Valid training days | 27 |
| Training days | 18 |
| Testing days | 9 |
| MAE | 2.43 kWh |
| RMSE | 3.40 kWh |
| R² | 0.971 |

The application also validates the saved model package and expected feature configuration before generating forecasts.

---

# Dashboard

The Streamlit dashboard provides operational views for:

- Overview
- Energy
- Comfort/environment
- Occupancy
- Forecasting
- Anomalies and alerts
- Saved anomalies
- Sensor information

The anomaly section supports detecting anomalies, saving them to PostgreSQL, viewing persisted anomalies, and visualizing severity.

---

# Docker Architecture

Docker Compose orchestrates four services:

```text
                    Docker Compose
                          |
        ┌─────────────────┼─────────────────┐
        │                 │                 │
        ▼                 ▼                 ▼
   PostgreSQL          ETL + ML          FastAPI
     :5432                                :8000
                                           |
                                           ▼
                                      Streamlit
                                        :8501
```

## Services

### PostgreSQL

```text
postgres:16
Port: 5432
```

### ETL

Runs:

```text
python -m etl.pipeline
python -m etl.train_forecast_model
```

### FastAPI

Runs:

```text
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Streamlit

Runs:

```text
streamlit run dashboard/app.py --server.address=0.0.0.0 --server.port=8501
```

---

# Performance Validation

Database performance was validated with PostgreSQL `EXPLAIN ANALYZE`.

Test query:

```sql
EXPLAIN ANALYZE
SELECT *
FROM sensor_readings
WHERE timestamp >= '2026-08-01 00:00:00'
  AND timestamp < '2026-08-08 00:00:00';
```

The execution plan used:

```text
Index Scan using idx_sensor_readings_timestamp
```

Validated result:

```text
Rows returned: 672
Actual execution time: approximately 0.494 ms
```

This confirms that the timestamp range query uses the timestamp index.

The database also enforces uniqueness for:

```text
(sensor_id, timestamp)
```

---

# Validated Results

## Dataset

```text
Sensor readings: 2,892
```

## Data Quality

```text
Missing values: 0
Duplicate rows: 0
```

Validated ranges:

```text
Power:       3.49 - 12.51 kW
Temperature: 19.03 - 25.72 °C
Humidity:    39.91 - 56.85 %
```

## PostgreSQL

Current tables:

```text
sensors
sensor_readings
anomalies
```

Validated `sensor_readings` count:

```text
2,892
```

## ETL First Load

```text
Raw rows:           2892
New rows:           2892
Cleaned rows:       2892
Inserted rows:      2892
Skipped duplicates: 0
Pipeline status:    SUCCESS
```

## Incremental ETL Run

```text
New records found: 0
Old records skipped: 2892
```

This confirms timestamp-based incremental processing is working.

## Forecast Model

```text
Model: Random Forest Energy Forecast Model
Training days: 27
MAE:  2.43 kWh
RMSE: 3.40 kWh
R²:   0.971
```

## Docker

Validated:

```text
PostgreSQL → healthy
FastAPI    → healthy
Streamlit  → running
ETL        → completed successfully
```

---

# Environment Variables

Database configuration is supplied through:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@db:5432/smart_building
```

For local development, this can point to the Docker PostgreSQL service.

For AWS deployment, the same variable can point to the RDS PostgreSQL endpoint.

### Security

Never commit real credentials to GitHub.

Use:

```text
.env
```

or deployment-platform environment variables.

Recommended repository file:

```text
.env.example
```

with placeholder values only.

---

# Local Development

## 1. Create Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv
```

Activate:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

## 3. Configure Database

Example:

```powershell
$env:DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/smart_building"
```

## 4. Run FastAPI

```powershell
uvicorn app.main:app --reload
```

API:

```text
http://localhost:8000
```

Swagger:

```text
http://localhost:8000/docs
```

## 5. Run Streamlit

```powershell
streamlit run dashboard/app.py
```

Dashboard:

```text
http://localhost:8501
```

---

# Docker Deployment

Build and start:

```powershell
docker compose up -d --build
```

Check services:

```powershell
docker compose ps
```

View logs:

```powershell
docker compose logs
```

Check API health:

```powershell
Invoke-RestMethod "http://localhost:8000/health"
```

Open:

```text
API:       http://localhost:8000
Swagger:   http://localhost:8000/docs
Dashboard: http://localhost:8501
```

Stop:

```powershell
docker compose down
```

---

# API Examples

## Health

```powershell
Invoke-RestMethod "http://localhost:8000/health"
```

## Energy Metrics

```powershell
Invoke-RestMethod "http://localhost:8000/metrics/energy?start=2026-08-01&end=2026-08-31"
```

## Energy Time Series

```powershell
Invoke-RestMethod "http://localhost:8000/metrics/energy/timeseries?start=2026-08-01&end=2026-08-31"
```

## Comfort

```powershell
Invoke-RestMethod "http://localhost:8000/metrics/comfort?date=2026-08-31"
```

## Occupancy

```powershell
Invoke-RestMethod "http://localhost:8000/metrics/occupancy?start=2026-08-01&end=2026-08-31"
```

## Sensors

```powershell
Invoke-RestMethod "http://localhost:8000/sensors"
```

## Forecast

```powershell
Invoke-RestMethod "http://localhost:8000/forecast?days=30"
```

## Detect Anomalies

```powershell
Invoke-RestMethod "http://localhost:8000/anomalies?start=2026-08-01&end=2026-09-01"
```

## Save Anomalies

```powershell
Invoke-RestMethod -Method POST "http://localhost:8000/anomalies/save?metric=power&start=2026-08-01T00:00:00&end=2026-09-01T00:00:00"
```

## Saved Anomalies

```powershell
Invoke-RestMethod "http://localhost:8000/anomalies/saved?metric=power&limit=100"
```

---

# ETL Reliability

The ETL workflow is designed to be safely rerunnable.

## First Run

```text
Read raw records
      ↓
Clean
      ↓
Validate
      ↓
Insert
      ↓
Update watermark
```

## Subsequent Run

```text
Read raw records
      ↓
Read watermark
      ↓
timestamp > watermark
      ↓
Process new records only
```

When no new data exists:

```text
No new records found.
ETL pipeline completed with no new data.
```

The watermark is updated only after successful database loading.

This prevents the pipeline from advancing its state before the corresponding data has been loaded successfully.

---

# Testing & Validation

The project has been validated across:

### API

- Health
- Sensors
- Energy metrics
- Energy time series
- Comfort
- Occupancy
- Analytics
- Forecast
- Anomaly detection
- Saved anomalies

### Dashboard

- Application startup
- API integration
- Energy analytics
- Comfort analytics
- Occupancy analytics
- Forecast
- Anomaly detection
- Saved anomaly display

### ETL

- First load
- Cleaning
- Validation
- Duplicate handling
- PostgreSQL insertion
- Watermarking
- No-new-data execution

### Database

- PostgreSQL connectivity
- Schema
- Row counts
- Unique constraints
- Timestamp index
- `EXPLAIN ANALYZE`

### Containers

- PostgreSQL health
- ETL completion
- FastAPI health
- Streamlit availability
- Service dependencies

---

# AWS Production Roadmap

The project roadmap is:

```text
15. README + Architecture       ✓
        ↓
16. AWS RDS
        ↓
17. AWS EC2
        ↓
18. Docker Deployment on EC2
        ↓
19. RDS Connection
        ↓
20. AWS Security / Environment Variables
        ↓
21. CloudWatch Logs
        ↓
22. Final Production Testing
        ↓
23. GitHub Final Project
        ↓
24. Resume + LinkedIn
```

---

# Future Cloud Architecture

```text
                         INTERNET
                            |
                            v
                    ┌───────────────┐
                    │    AWS EC2    │
                    │               │
                    │    Docker     │
                    │               │
                    │  ┌─────────┐  │
                    │  │ FastAPI │  │
                    │  └─────────┘  │
                    │               │
                    │  ┌─────────┐  │
                    │  │Streamlit│  │
                    │  └─────────┘  │
                    │               │
                    │  ┌─────────┐  │
                    │  │ ETL + ML│  │
                    │  └─────────┘  │
                    └───────┬───────┘
                            |
                     Private DB Path
                            |
                            v
                    ┌───────────────┐
                    │    AWS RDS    │
                    │  PostgreSQL   │
                    └───────┬───────┘
                            |
                            v
                    ┌───────────────┐
                    │  CloudWatch   │
                    │ Logs/Metrics  │
                    └───────────────┘
```

Planned cloud components:

- AWS RDS PostgreSQL
- AWS EC2
- Docker deployment
- Security groups
- Environment variables
- Private database connectivity
- CloudWatch logging
- Production health checks

---

# Engineering Notes

## Time-Series Design

Sensor readings are timestamped observations. Timestamp-based database indexing supports efficient range queries.

## Database Safety

Database uniqueness is enforced at the PostgreSQL layer rather than relying only on application logic.

## Incremental Processing

The timestamp watermark avoids unnecessary processing of previously handled records.

## ML Reproducibility

The forecasting model is saved as a Joblib artifact. The application validates required model fields and feature compatibility before using the artifact.

## Separation of Concerns

The project separates:

```text
API Routes
    ↓
Services
    ↓
Database
```

and:

```text
ETL
    ↓
Processed Data
    ↓
Database
    ↓
Analytics / ML
```

This structure improves maintainability, testing, and deployment.

---

# Known Development Considerations

- The current dataset is synthetic and intended for development/demo purposes.
- Production sensor ingestion can later be replaced by MQTT, Kafka, REST ingestion, or another IoT gateway.
- The forecasting model should be retrained when sufficient new historical data becomes available.
- Model artifacts should be rebuilt using a compatible scikit-learn environment.
- Production credentials must never be committed to source control.
- AWS deployment should use restrictive security groups and private database connectivity.
- The current Docker Compose setup is the local/containerized baseline for the upcoming AWS deployment stages.

---

# License

This project is currently intended as a portfolio and educational smart-building analytics project.

If the repository is intended for public reuse, add an explicit open-source license such as MIT.
