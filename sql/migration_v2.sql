-- Run once against an existing database created by the older project.
-- This migration aligns the existing schema with the v2 code.

BEGIN;

INSERT INTO sensors (
    sensor_id,
    sensor_name,
    sensor_type,
    zone,
    building
)
VALUES (
    1,
    'Main Building Sensor',
    'Environmental + Energy',
    'Zone A',
    'Smart Building'
)
ON CONFLICT (sensor_id) DO NOTHING;

-- Remove duplicate anomaly records before creating the unique index.
DELETE FROM anomalies a
USING anomalies b
WHERE a.anomaly_id > b.anomaly_id
  AND a.sensor_id = b.sensor_id
  AND a.timestamp = b.timestamp
  AND a.metric = b.metric;

CREATE UNIQUE INDEX IF NOT EXISTS uq_anomaly_sensor_timestamp_metric_idx
ON anomalies(sensor_id, timestamp, metric);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_sensor_timestamp
ON sensor_readings(sensor_id, timestamp);

COMMIT;
