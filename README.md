# Smart Building Energy & Environment Analytics Platform

An end-to-end smart-building analytics system built with Python, FastAPI,
PostgreSQL, Pandas, Scikit-learn and Streamlit.

## Implemented modules

- Sensor data ingestion
- Incremental ETL with watermarking
- PostgreSQL storage
- Energy analytics
- Comfort analytics
- Occupancy analytics
- Z-score anomaly detection
- Persistent anomaly alerts
- Random Forest feature-based energy forecasting
- Complete-day data quality filtering (15-minute readings)
- Forecast risk classification
- Streamlit dashboard
- Automated ETL/forecast scheduler
- Pytest tests
- Docker + Docker Compose

## Architecture

```text
Synthetic / IoT Sensor Data
          |
          v
      ETL Pipeline
  Extract -> Clean -> Validate
          |
          v
      PostgreSQL
          |
          v
       FastAPI
    /metrics /analytics
    /anomalies /forecast
          |
          v
      Streamlit
       Dashboard
```

## Local setup

### 1. Create environment

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure database

Create `.env`:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/smart_building
API_BASE_URL=http://127.0.0.1:8000
```

Run `sql/schema.sql` in PostgreSQL.

If you already have the old database, run:

```text
sql/migration_v2.sql
```

### 3. Load sensor data

```bash
python -m etl.pipeline
```

### 4. Train forecast model

```bash
python -m etl.train_forecast_model
```

The production model is a Random Forest regressor. Partial days are excluded from model evaluation so an incomplete current day does not artificially produce a poor R² score.

### 5. Start API

```bash
uvicorn app.main:app --reload
```

API:
`http://127.0.0.1:8000`

Swagger:
`http://127.0.0.1:8000/docs`

### 6. Start dashboard

Open another terminal:

```bash
streamlit run dashboard/app.py
```

Dashboard:
`http://localhost:8501`

## Docker

Docker Compose starts PostgreSQL, runs the ETL pipeline, trains the forecast model, then starts FastAPI and Streamlit.

```bash
docker compose up --build
```

If you are replacing an older database volume and want a clean first run:

```bash
docker compose down -v
docker compose up --build
```

Then open:

- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- Dashboard: `http://localhost:8501`

## Important data rule

The synthetic dataset contains simulated timestamps. These are demo timestamps,
not real-world current sensor timestamps.

The ETL watermark prevents already-processed timestamps from being loaded again.
