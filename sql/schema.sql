-- Smart Building Analytics Platform
-- PostgreSQL schema

CREATE TABLE IF NOT EXISTS sensors (
    sensor_id SERIAL PRIMARY KEY,
    sensor_name VARCHAR(100) NOT NULL,
    sensor_type VARCHAR(50) NOT NULL,
    zone VARCHAR(100) NOT NULL,
    building VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS sensor_readings (
    reading_id SERIAL PRIMARY KEY,
    sensor_id INTEGER NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    temperature DOUBLE PRECISION,
    humidity DOUBLE PRECISION,
    occupancy INTEGER,
    power_kw DOUBLE PRECISION,
    CONSTRAINT uq_sensor_timestamp
        UNIQUE (sensor_id, timestamp),
    CONSTRAINT fk_sensor_reading_sensor
        FOREIGN KEY (sensor_id)
        REFERENCES sensors(sensor_id)
);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_timestamp
    ON sensor_readings(timestamp);

CREATE INDEX IF NOT EXISTS idx_sensor_readings_sensor_timestamp
    ON sensor_readings(sensor_id, timestamp);

CREATE TABLE IF NOT EXISTS anomalies (
    anomaly_id SERIAL PRIMARY KEY,
    sensor_id INTEGER NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    metric VARCHAR(50) NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    z_score DOUBLE PRECISION NOT NULL,
    severity VARCHAR(20) NOT NULL,
    reason TEXT NOT NULL,
    detected_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_anomaly_sensor
        FOREIGN KEY (sensor_id)
        REFERENCES sensors(sensor_id),
    CONSTRAINT uq_anomaly_sensor_timestamp_metric
        UNIQUE (sensor_id, timestamp, metric)
);

CREATE INDEX IF NOT EXISTS idx_anomalies_metric_timestamp
    ON anomalies(metric, timestamp);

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

SELECT setval(
    pg_get_serial_sequence('sensors', 'sensor_id'),
    GREATEST((SELECT MAX(sensor_id) FROM sensors), 1),
    true
);
