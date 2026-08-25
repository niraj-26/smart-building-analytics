/*
============================================================
Smart Building Analytics
Database Performance Indexes
============================================================

Purpose:
--------
Create indexes required for efficient time-series queries.

The sensor_readings table is frequently queried using
timestamp ranges for:

- Energy analytics
- Environmental analytics
- Occupancy analytics
- Forecasting
- Anomaly detection

Important:
----------
The database already has a unique constraint on
(sensor_id, timestamp).

Therefore, we do NOT create another identical composite index.
Instead, we create a dedicated timestamp index.
*/


-- =========================================================
-- INDEX 1: Timestamp Index
-- =========================================================

CREATE INDEX IF NOT EXISTS idx_sensor_readings_timestamp
ON sensor_readings(timestamp);


/*
============================================================
Index Design Notes
============================================================

1. idx_sensor_readings_timestamp
   Supports time-range queries on timestamp.

2. Unique constraint on (sensor_id, timestamp)
   Prevents duplicate sensor readings and supports
   sensor-specific time-range lookups.

3. Indexes should be added based on actual query patterns.
   Excessive indexes increase storage usage and can slow
   INSERT/UPDATE operations because indexes must also
   be maintained.
*/