"""
Smart Building Sensor Data Generator

Purpose:
--------
Generate realistic synthetic IoT sensor data for the
Smart Building Energy & Environment Analytics Platform.

The generated data simulates relationships between:

- Occupancy
- Temperature
- Humidity
- HVAC demand
- Power consumption
- Working hours
- Weekdays and weekends
- Abnormal power spikes

Output:
-------
data/synthetic/synthetic_sensor_data.csv
"""

import os

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

# Number of days of historical sensor data.
NUM_DAYS = 30

# Number of sensor devices.
#
# We are keeping this as 1 for now so that it works
# with your current database setup.
#
# Later we can expand this to multiple zones/sensors.
NUM_SENSORS = 1

# Sensor readings are generated every 15 minutes.
FREQUENCY = "15min"

# Starting timestamp of the simulated building.
START_DATE = "2026-08-01 00:00:00"

# Output directory.
OUTPUT_DIR = "data/synthetic"

# Output CSV file.
OUTPUT_PATH = os.path.join(
    OUTPUT_DIR,
    "synthetic_sensor_data.csv"
)

# Random seed makes the generated dataset
# reproducible.
#
# This means that if we run the script again,
# we get the same type of dataset.
RANDOM_SEED = 42

# Set random seed.
np.random.seed(RANDOM_SEED)


# ============================================================
# GENERATE TIMESTAMP DATA
# ============================================================

def generate_timestamps():
    """
    Generate timestamps at 15-minute intervals
    for the configured number of days.
    """

    total_intervals = (
        NUM_DAYS * 24 * 4
    )

    timestamps = pd.date_range(
        start=START_DATE,
        periods=total_intervals,
        freq=FREQUENCY
    )

    return timestamps


# ============================================================
# OCCUPANCY GENERATION
# ============================================================

def generate_occupancy(timestamp):
    """
    Generate realistic building occupancy.

    Business assumptions:

    Weekdays:
        - Low occupancy during night
        - Higher occupancy during working hours
        - Slight reduction during lunch

    Weekends:
        - Much lower occupancy
    """

    hour = timestamp.hour
    minute = timestamp.minute

    current_time = (
        hour + minute / 60
    )

    weekday = timestamp.weekday()

    # --------------------------------------------------------
    # Weekend behavior
    # --------------------------------------------------------

    if weekday >= 5:

        # Very low occupancy on weekends.
        base_occupancy = np.random.choice(
            [0, 1, 2, 3],
            p=[0.45, 0.30, 0.20, 0.05]
        )

        return base_occupancy

    # --------------------------------------------------------
    # Weekday night
    # --------------------------------------------------------

    if (
        current_time < 7
        or current_time >= 19
    ):

        occupancy = np.random.choice(
            [0, 1, 2],
            p=[0.65, 0.25, 0.10]
        )

        return occupancy

    # --------------------------------------------------------
    # Weekday working hours
    # --------------------------------------------------------

    if 7 <= current_time < 9:

        # Employees gradually arrive.
        occupancy = np.random.randint(
            2,
            7
        )

    elif 9 <= current_time < 12:

        # Peak morning occupancy.
        occupancy = np.random.randint(
            6,
            11
        )

    elif 12 <= current_time < 14:

        # Lunch period.
        occupancy = np.random.randint(
            3,
            8
        )

    elif 14 <= current_time < 17:

        # Afternoon working period.
        occupancy = np.random.randint(
            6,
            11
        )

    elif 17 <= current_time < 19:

        # Employees gradually leave.
        occupancy = np.random.randint(
            2,
            7
        )

    else:

        occupancy = np.random.randint(
            0,
            3
        )

    return occupancy


# ============================================================
# TEMPERATURE GENERATION
# ============================================================

def generate_temperature(
    timestamp,
    occupancy
):
    """
    Generate realistic indoor temperature.

    Temperature changes based on:

    - Time of day
    - Small random variation
    - Occupancy heat contribution
    """

    hour = timestamp.hour
    minute = timestamp.minute

    current_time = (
        hour + minute / 60
    )

    # --------------------------------------------------------
    # Daily temperature pattern
    # --------------------------------------------------------

    # Highest temperature approximately
    # during afternoon.
    daily_effect = (
        2.2
        * np.sin(
            (
                current_time - 8
            )
            * 2
            * np.pi
            / 24
        )
    )

    # Base indoor temperature.
    base_temperature = 22.0

    # Occupants produce small amount of heat.
    occupancy_effect = (
        occupancy * 0.08
    )

    # Random sensor noise.
    noise = np.random.normal(
        0,
        0.35
    )

    temperature = (
        base_temperature
        + daily_effect
        + occupancy_effect
        + noise
    )

    # Keep temperature within realistic limits.
    temperature = np.clip(
        temperature,
        18.0,
        30.0
    )

    return round(
        float(temperature),
        2
    )


# ============================================================
# HUMIDITY GENERATION
# ============================================================

def generate_humidity(
    temperature,
    occupancy
):
    """
    Generate indoor relative humidity.

    Humidity is influenced by:

    - Temperature
    - Occupancy
    - Random sensor variation
    """

    # Start around 48%.
    base_humidity = 48.0

    # Higher temperature generally reduces
    # relative humidity in this simplified simulation.
    temperature_effect = (
        (22.0 - temperature)
        * 1.2
    )

    # More occupants slightly increase humidity.
    occupancy_effect = (
        occupancy * 0.25
    )

    noise = np.random.normal(
        0,
        2.0
    )

    humidity = (
        base_humidity
        + temperature_effect
        + occupancy_effect
        + noise
    )

    humidity = np.clip(
        humidity,
        30.0,
        70.0
    )

    return round(
        float(humidity),
        2
    )


# ============================================================
# POWER GENERATION
# ============================================================

def generate_power(
    timestamp,
    temperature,
    occupancy
):
    """
    Generate building power consumption.

    Power is influenced by:

    1. Base building load
    2. Occupancy
    3. HVAC demand
    4. Working hours
    5. Random variation
    """

    hour = timestamp.hour
    minute = timestamp.minute

    current_time = (
        hour + minute / 60
    )

    weekday = timestamp.weekday()

    # --------------------------------------------------------
    # Base building load
    # --------------------------------------------------------

    base_power = 4.0

    # --------------------------------------------------------
    # Occupancy-related power
    # --------------------------------------------------------

    # More people generally mean:
    # - lighting
    # - computers
    # - equipment
    # - ventilation
    #
    # Therefore power increases with occupancy.

    occupancy_power = (
        occupancy * 0.45
    )

    # --------------------------------------------------------
    # HVAC power
    # --------------------------------------------------------

    # HVAC demand increases when indoor
    # temperature moves away from a comfortable range.

    comfortable_temperature = 22.0

    temperature_difference = abs(
        temperature
        - comfortable_temperature
    )

    hvac_power = (
        temperature_difference
        * 0.55
    )

    # --------------------------------------------------------
    # Working-hour building load
    # --------------------------------------------------------

    if (
        weekday < 5
        and 8 <= current_time < 18
    ):

        working_hour_load = 1.5

    else:

        working_hour_load = 0.3

    # --------------------------------------------------------
    # Random sensor variation
    # --------------------------------------------------------

    noise = np.random.normal(
        0,
        0.35
    )

    power = (
        base_power
        + occupancy_power
        + hvac_power
        + working_hour_load
        + noise
    )

    # Power cannot be negative.
    power = max(
        power,
        0
    )

    return round(
        float(power),
        2
    )


# ============================================================
# ANOMALY INJECTION
# ============================================================

def add_power_anomalies(df):
    """
    Inject a few intentional power spikes.

    These anomalies simulate situations such as:

    - HVAC malfunction
    - Equipment overload
    - Unexpected energy consumption

    This gives our anomaly detection system
    something meaningful to detect.
    """

    anomaly_indices = [
        500,
        1500,
        2500
    ]

    for index in anomaly_indices:

        if index < len(df):

            # Add a significant power spike.
            df.loc[
                index,
                "power_kw"
            ] = round(
                df.loc[
                    index,
                    "power_kw"
                ]
                + 6.0,
                2
            )

    return df


# ============================================================
# MAIN DATA GENERATION FUNCTION
# ============================================================

def generate_sensor_data():
    """
    Generate the complete synthetic sensor dataset.
    """

    timestamps = generate_timestamps()

    records = []

    for sensor_id in range(
        1,
        NUM_SENSORS + 1
    ):

        for timestamp in timestamps:

            # Generate occupancy first because
            # occupancy influences temperature
            # and power consumption.
            occupancy = generate_occupancy(
                timestamp
            )

            temperature = generate_temperature(
                timestamp,
                occupancy
            )

            humidity = generate_humidity(
                temperature,
                occupancy
            )

            power_kw = generate_power(
                timestamp,
                temperature,
                occupancy
            )

            records.append(
                {
                    "sensor_id": sensor_id,
                    "timestamp": timestamp,
                    "temperature": temperature,
                    "humidity": humidity,
                    "occupancy": occupancy,
                    "power_kw": power_kw
                }
            )

    df = pd.DataFrame(
        records
    )

    # Add a few intentional abnormal readings.
    df = add_power_anomalies(
        df
    )

    return df


# ============================================================
# SAVE DATASET
# ============================================================

def save_dataset(df):
    """
    Create output directory if it does not exist
    and save the generated dataset as CSV.
    """

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_PATH,
        index=False
    )

    print(
        f"\nDataset saved to: {OUTPUT_PATH}"
    )


# ============================================================
# DATASET SUMMARY
# ============================================================

def print_summary(df):
    """
    Print useful information about the
    generated dataset.
    """

    print("\n")
    print("=" * 60)
    print("SMART BUILDING DATASET SUMMARY")
    print("=" * 60)

    print(
        f"Total rows: {len(df)}"
    )

    print(
        f"Number of sensors: "
        f"{df['sensor_id'].nunique()}"
    )

    print(
        f"Start timestamp: "
        f"{df['timestamp'].min()}"
    )

    print(
        f"End timestamp: "
        f"{df['timestamp'].max()}"
    )

    print(
        f"Number of days: "
        f"{df['timestamp'].dt.date.nunique()}"
    )

    print("\nPower statistics:")

    print(
        f"Minimum: "
        f"{df['power_kw'].min():.2f} kW"
    )

    print(
        f"Maximum: "
        f"{df['power_kw'].max():.2f} kW"
    )

    print(
        f"Average: "
        f"{df['power_kw'].mean():.2f} kW"
    )

    print("\nTemperature statistics:")

    print(
        f"Minimum: "
        f"{df['temperature'].min():.2f} °C"
    )

    print(
        f"Maximum: "
        f"{df['temperature'].max():.2f} °C"
    )

    print(
        f"Average: "
        f"{df['temperature'].mean():.2f} °C"
    )

    print("\nHumidity statistics:")

    print(
        f"Minimum: "
        f"{df['humidity'].min():.2f}%"
    )

    print(
        f"Maximum: "
        f"{df['humidity'].max():.2f}%"
    )

    print(
        f"Average: "
        f"{df['humidity'].mean():.2f}%"
    )

    print("\nOccupancy statistics:")

    print(
        f"Minimum: "
        f"{df['occupancy'].min()}"
    )

    print(
        f"Maximum: "
        f"{df['occupancy'].max()}"
    )

    print(
        f"Average: "
        f"{df['occupancy'].mean():.2f}"
    )

    print("\nFirst 5 rows:")

    print(
        df.head()
    )

    print("\nLast 5 rows:")

    print(
        df.tail()
    )

    print(
        "=" * 60
    )


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":

    print(
        "Generating realistic smart-building sensor data..."
    )

    df = generate_sensor_data()

    print_summary(
        df
    )

    save_dataset(
        df
    )

    print(
        "\nData generation completed successfully."
    )