# ETL Pipeline

## Objective

The ETL pipeline extracts smart-building sensor readings
from CSV files, validates and transforms the data, and
loads the cleaned records into PostgreSQL.

## ETL Flow

CSV
↓
Extract
↓
Pandas DataFrame
↓
Data Cleaning
↓
Data Validation
↓
Processed CSV
↓
SQLAlchemy
↓
PostgreSQL

## Extract

Pandas is used to read raw CSV sensor data.

## Transform

The pipeline:

- Converts timestamps to datetime.
- Removes invalid timestamps.
- Removes duplicate sensor readings.
- Validates power consumption.
- Validates temperature.
- Validates humidity.

## Load

The cleaned dataset is loaded into PostgreSQL using
SQLAlchemy.

## Validation

The pipeline reports:

- Total records
- Missing values
- Duplicate records
- Power range
- Temperature range
- Humidity range

## Design Decision

The ETL process is separated from the API layer so that
batch data ingestion can be tested independently from
real-time API ingestion.