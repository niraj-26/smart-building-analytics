-- Verify total number of sensor readings.
SELECT COUNT(*)
FROM sensor_readings;


-- Check latest sensor readings.
SELECT *
FROM sensor_readings
ORDER BY timestamp DESC
LIMIT 10;


-- Calculate average environmental and energy metrics.
SELECT
    AVG(temperature) AS average_temperature,
    AVG(humidity) AS average_humidity,
    AVG(occupancy) AS average_occupancy,
    AVG(power_kw) AS average_power
FROM sensor_readings;


-- Find maximum power consumption.
SELECT
    MAX(power_kw) AS maximum_power
FROM sensor_readings;


-- Calculate daily average power consumption.
SELECT
    DATE(timestamp) AS reading_date,
    AVG(power_kw) AS average_power
FROM sensor_readings
GROUP BY DATE(timestamp)
ORDER BY reading_date;


-- Analyze hourly power consumption.
SELECT
    EXTRACT(HOUR FROM timestamp) AS hour,
    AVG(power_kw) AS average_power
FROM sensor_readings
GROUP BY EXTRACT(HOUR FROM timestamp)
ORDER BY hour;