# Database Performance Benchmark

## Dataset

Table: sensor_readings

Rows: 2,892

## Indexes

- Unique constraint on (sensor_id, timestamp)
- idx_sensor_readings_timestamp on timestamp

## Test Query

```sql
EXPLAIN ANALYZE
SELECT
    *
FROM sensor_readings
WHERE timestamp >= '2026-08-01 00:00:00'
  AND timestamp < '2026-08-08 00:00:00';


