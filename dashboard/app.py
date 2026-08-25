import os
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

from api_client import get_api_data, post_api_data


st.set_page_config(
    page_title="Smart Building Analytics",
    page_icon="🏢",
    layout="wide",
)

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")


@st.cache_data(ttl=30)
def load_data_range():
    return get_api_data("/analytics/data-range")


@st.cache_data(ttl=30)
def load_overview():
    return get_api_data("/analytics/overview")


def safe_date(value, fallback):
    try:
        return pd.to_datetime(value).date()
    except Exception:
        return fallback


def empty_message(message):
    st.info(message)


# ------------------------------------------------------------
# HEADER / SIDEBAR
# ------------------------------------------------------------

st.title("🏢 Smart Building Analytics Platform")
st.caption(
    "Energy, Comfort, Occupancy, Anomaly and Forecast Analytics"
)

try:
    data_range = load_data_range()
    overview = load_overview()
    min_date = safe_date(
        data_range.get("min_timestamp"),
        date.today(),
    )
    max_date = safe_date(
        data_range.get("max_timestamp"),
        date.today(),
    )
except Exception as exc:
    st.sidebar.error("Backend API unavailable")
    st.error(f"Unable to connect to FastAPI backend: {exc}")
    st.stop()

st.sidebar.title("Dashboard")
page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Energy Analytics",
        "Comfort Analytics",
        "Occupancy Analytics",
        "Anomalies & Alerts",
        "Forecast & Risk",
    ],
)

st.sidebar.success("Backend API Connected")
st.sidebar.caption(
    f"Data: {min_date} → {max_date}"
)


# ============================================================
# OVERVIEW
# ============================================================

if page == "Overview":
    st.header("Building Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Energy",
        f"{overview.get('total_energy_kwh', 0):.2f} kWh",
    )
    c2.metric(
        "Average Power",
        f"{overview.get('average_power_kw', 0):.2f} kW",
    )
    c3.metric(
        "Peak Power",
        f"{overview.get('peak_power_kw', 0):.2f} kW",
    )
    c4.metric(
        "Average Occupancy",
        f"{overview.get('average_occupancy', 0):.2f}",
    )

    st.divider()

    c1, c2, c3 = st.columns(3)
    c1.metric("Sensors", overview.get("sensor_count", 0))
    c2.metric("Readings", overview.get("reading_count", 0))
    c3.metric(
        "Maximum Occupancy",
        overview.get("maximum_occupancy", 0),
    )

    st.subheader("Environmental Snapshot")
    e1, e2, e3 = st.columns(3)
    e1.metric(
        "Average Temperature",
        f"{overview.get('average_temperature', 0):.2f} °C",
    )
    e2.metric(
        "Average Humidity",
        f"{overview.get('average_humidity', 0):.2f} %",
    )
    e3.metric(
        "Data Range",
        f"{min_date} → {max_date}",
    )

    st.success("Smart Building Analytics backend is healthy.")

    with st.expander("View Overview API Response"):
        st.json(overview)


# ============================================================
# ENERGY
# ============================================================

elif page == "Energy Analytics":
    st.header("Energy Analytics")
    st.write("Analyze building energy consumption for a selected period.")

    default_start = max(min_date, max_date - timedelta(days=6))

    c1, c2 = st.columns(2)
    start_date = c1.date_input(
        "Start Date",
        value=default_start,
        min_value=min_date,
        max_value=max_date,
    )
    end_date = c2.date_input(
        "End Date",
        value=max_date,
        min_value=min_date,
        max_value=max_date,
    )

    if start_date > end_date:
        st.error("Start date cannot be greater than end date.")
        st.stop()

    start_dt = f"{start_date}T00:00:00"
    end_dt = f"{end_date + timedelta(days=1)}T00:00:00"

    try:
        data = get_api_data(
            "/metrics/energy",
            {"start": start_dt, "end": end_dt},
        )

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Readings", data["reading_count"])
        c2.metric("Total Energy", f"{data['total_energy_kwh']:.2f} kWh")
        c3.metric("Average Power", f"{data['average_power_kw']:.2f} kW")
        c4.metric("Peak Power", f"{data['peak_power_kw']:.2f} kW")
        c5.metric("Minimum Power", f"{data['minimum_power_kw']:.2f} kW")

        st.divider()
        st.subheader("Power Consumption Trend")

        ts = get_api_data(
            "/metrics/energy/timeseries",
            {"start": start_dt, "end": end_dt},
        )
        df = pd.DataFrame(ts.get("data", []))

        if df.empty:
            empty_message("No energy readings available for this period.")
        else:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            fig = px.line(
                df,
                x="timestamp",
                y="power_kw",
                color="sensor_id",
                markers=False,
                title="Power Consumption Over Time",
            )
            fig.update_layout(
                height=480,
                xaxis_title="Time",
                yaxis_title="Power (kW)",
                hovermode="x unified",
            )
            st.plotly_chart(fig, width="stretch")

        with st.expander("View Energy API Response"):
            st.json(data)

    except Exception as exc:
        st.error(f"Energy analytics error: {exc}")


# ============================================================
# COMFORT
# ============================================================

elif page == "Comfort Analytics":
    st.header("Comfort Analytics")
    st.write("Analyze temperature, humidity and occupancy by sensor.")

    selected_date = st.date_input(
        "Select Date",
        value=max_date,
        min_value=min_date,
        max_value=max_date,
    )

    try:
        data = get_api_data(
            "/metrics/comfort",
            {"date": str(selected_date)},
        )
        sensors = data.get("sensors", {})

        if not sensors:
            empty_message("No comfort data available for the selected date.")
        else:
            df = pd.DataFrame.from_dict(sensors, orient="index")
            df.index.name = "sensor_id"
            df = df.reset_index()

            # Building-wide summary: aggregate all sensors, not sensor 1 only.
            total_readings = df["reading_count"].sum()
            weighted_temp = (
                (df["average_temperature"] * df["reading_count"]).sum()
                / total_readings
                if total_readings else 0
            )
            weighted_humidity = (
                (df["average_humidity"] * df["reading_count"]).sum()
                / total_readings
                if total_readings else 0
            )

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Average Temperature", f"{weighted_temp:.2f} °C")
            c2.metric("Average Humidity", f"{weighted_humidity:.2f} %")
            c3.metric(
                "Average Occupancy",
                f"{df['average_occupancy'].mean():.2f}",
            )
            c4.metric(
                "Maximum Occupancy",
                int(df["maximum_occupancy"].max()),
            )

            st.divider()
            st.subheader(f"Sensor Comfort — {selected_date}")

            st.dataframe(
                df.round(2),
                hide_index=True,
            )

            chart_df = df.melt(
                id_vars=["sensor_id"],
                value_vars=[
                    "average_temperature",
                    "average_humidity",
                ],
                var_name="metric",
                value_name="value",
            )

            fig = px.bar(
                chart_df,
                x="sensor_id",
                y="value",
                color="metric",
                barmode="group",
                title="Average Temperature and Humidity by Sensor",
            )
            fig.update_layout(height=420)
            st.plotly_chart(fig, width="stretch")

            with st.expander("View Comfort API Response"):
                st.json(data)

    except Exception as exc:
        st.error(f"Comfort analytics error: {exc}")


# ============================================================
# OCCUPANCY ANALYTICS
# ============================================================

elif page == "Occupancy Analytics":

    st.title("Occupancy Analytics")

    st.write(
        "Analyze building occupancy for a selected date."
    )

    # --------------------------------------------------------
    # DATE SELECTION
    # --------------------------------------------------------

    selected_date = st.date_input(
        "Select Date",
        value=date(2026, 8, 31),
        key="occupancy_date"
    )

    # --------------------------------------------------------
    # DATE RANGE
    # --------------------------------------------------------

    start_dt = f"{selected_date}T00:00:00"
    end_dt = f"{selected_date + timedelta(days=1)}T00:00:00"

    # --------------------------------------------------------
    # OCCUPANCY ANALYTICS
    # --------------------------------------------------------

    try:

        # ====================================================
        # 1. OCCUPANCY SUMMARY API
        # ====================================================

        summary = get_api_data(
            "/metrics/occupancy",
            params={
                "start": start_dt,
                "end": end_dt
            }
        )

        # ====================================================
        # 2. OCCUPANCY TIME-SERIES API
        # ====================================================

        timeseries_response = get_api_data(
            "/metrics/occupancy/timeseries",
            params={
                "start": start_dt,
                "end": end_dt
            }
        )

        # ----------------------------------------------------
        # CREATE DATAFRAME
        # ----------------------------------------------------

        occupancy_df = pd.DataFrame(
            timeseries_response.get(
                "data",
                []
            )
        )

        # ----------------------------------------------------
        # CHECK DATA
        # ----------------------------------------------------

        if occupancy_df.empty:

            st.warning(
                f"No occupancy readings available for {selected_date}."
            )

        else:

            # =================================================
            # CLEAN DATA
            # =================================================

            if "timestamp" not in occupancy_df.columns:

                st.error(
                    "Timestamp column is missing from occupancy API response."
                )

            elif "occupancy" not in occupancy_df.columns:

                st.error(
                    "Occupancy column is missing from occupancy API response."
                )

            else:

                occupancy_df["timestamp"] = pd.to_datetime(
                    occupancy_df["timestamp"],
                    errors="coerce"
                )

                occupancy_df["occupancy"] = pd.to_numeric(
                    occupancy_df["occupancy"],
                    errors="coerce"
                )

                occupancy_df = occupancy_df.dropna(
                    subset=[
                        "timestamp",
                        "occupancy"
                    ]
                )

                occupancy_df = occupancy_df.sort_values(
                    "timestamp"
                )

                # =================================================
                # CALCULATE FROM ACTUAL TIME-SERIES
                # =================================================

                average_occupancy = float(
                    occupancy_df["occupancy"].mean()
                )

                minimum_occupancy = float(
                    occupancy_df["occupancy"].min()
                )

                maximum_occupancy = float(
                    occupancy_df["occupancy"].max()
                )

                reading_count = int(
                    len(occupancy_df)
                )

                # =================================================
                # OCCUPANCY SUMMARY
                # =================================================

                st.subheader(
                    "Occupancy Summary"
                )

                col1, col2, col3, col4 = st.columns(4)

                # -------------------------------------------------
                # Average
                # -------------------------------------------------

                with col1:

                    st.metric(
                        "Average Occupancy",
                        f"{average_occupancy:.2f}"
                    )

                # -------------------------------------------------
                # Minimum
                # -------------------------------------------------

                with col2:

                    st.metric(
                        "Minimum Occupancy",
                        f"{minimum_occupancy:.0f}"
                    )

                # -------------------------------------------------
                # Maximum
                # -------------------------------------------------

                with col3:

                    st.metric(
                        "Maximum Occupancy",
                        f"{maximum_occupancy:.0f}"
                    )

                # -------------------------------------------------
                # Readings
                # -------------------------------------------------

                with col4:

                    st.metric(
                        "Readings",
                        reading_count
                    )

                # =================================================
                # SELECTED DATE
                # =================================================

                st.divider()

                st.subheader(
                    "Selected Date"
                )

                st.info(
                    f"Showing occupancy analytics for "
                    f"**{selected_date}**."
                )

                # =================================================
                # OCCUPANCY TREND
                # =================================================

                st.divider()

                st.subheader(
                    "Occupancy Trend"
                )

                # -------------------------------------------------
                # PLOT
                # -------------------------------------------------

                if "sensor_id" in occupancy_df.columns:

                    fig = px.line(
                        occupancy_df,
                        x="timestamp",
                        y="occupancy",
                        color="sensor_id",
                        title="Occupancy Over Time"
                    )

                else:

                    fig = px.line(
                        occupancy_df,
                        x="timestamp",
                        y="occupancy",
                        title="Occupancy Over Time"
                    )

                fig.update_layout(
                    height=480,
                    xaxis_title="Time",
                    yaxis_title="Occupancy",
                    hovermode="x unified"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                # =================================================
                # TIME-SERIES STATISTICS
                # =================================================

                st.divider()

                st.subheader(
                    "Occupancy Time-Series Statistics"
                )

                stat1, stat2, stat3 = st.columns(3)

                with stat1:

                    st.metric(
                        "Time-Series Average",
                        f"{average_occupancy:.2f}"
                    )

                with stat2:

                    st.metric(
                        "Time-Series Minimum",
                        f"{minimum_occupancy:.0f}"
                    )

                with stat3:

                    st.metric(
                        "Time-Series Maximum",
                        f"{maximum_occupancy:.0f}"
                    )

                # =================================================
                # SENSOR-WISE SUMMARY
                # =================================================

                if "sensor_id" in occupancy_df.columns:

                    st.divider()

                    st.subheader(
                        "Sensor-wise Occupancy"
                    )

                    sensor_summary = (
                        occupancy_df
                        .groupby("sensor_id")["occupancy"]
                        .agg(
                            Average="mean",
                            Minimum="min",
                            Maximum="max",
                            Readings="count"
                        )
                        .reset_index()
                    )

                    sensor_summary["Average"] = (
                        sensor_summary["Average"]
                        .round(2)
                    )

                    sensor_summary["Minimum"] = (
                        sensor_summary["Minimum"]
                        .round(0)
                        .astype(int)
                    )

                    sensor_summary["Maximum"] = (
                        sensor_summary["Maximum"]
                        .round(0)
                        .astype(int)
                    )

                    sensor_summary["Readings"] = (
                        sensor_summary["Readings"]
                        .astype(int)
                    )

                    st.dataframe(
                        sensor_summary,
                        use_container_width=True,
                        hide_index=True
                    )

                # =================================================
                # RAW DATA
                # =================================================

                st.divider()

                with st.expander(
                    "View Occupancy Time-Series Data"
                ):

                    st.dataframe(
                        occupancy_df,
                        use_container_width=True,
                        hide_index=True
                    )

                # =================================================
                # API SUMMARY RESPONSE
                # =================================================

                with st.expander(
                    "View Occupancy API Response"
                ):

                    st.json(
                        summary
                    )

    except Exception as exc:

        st.error(
            f"Occupancy analytics error: {exc}"
        )

# ============================================================
# ANOMALIES
# ============================================================

elif page == "Anomalies & Alerts":
    st.header("🚨 Anomalies & Alerts")
    st.write("Detect abnormal building sensor behaviour using Z-score.")

    metric = st.selectbox(
        "Select Metric",
        ["power", "temperature", "humidity", "occupancy"],
    )

    try:
        anomaly_data = get_api_data(
            "/anomalies",
            {"metric": metric},
        )
        anomalies = anomaly_data.get("anomalies", [])
        threshold = float(anomaly_data.get("threshold", 2.5))

        df = pd.DataFrame(anomalies)

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Anomalies", len(anomalies))
        c2.metric("Detection Threshold", threshold)
        c3.metric("Selected Metric", metric.upper())

        if st.button(
            "💾 Save Detected Anomalies",
            disabled=not anomalies,
        ):
            result = post_api_data(
                "/anomalies/save",
                {"metric": metric},
            )
            st.success(
                f"Detected: {result['detected_anomalies']} | "
                f"Saved: {result['saved_anomalies']} | "
                f"Duplicates skipped: {result['skipped_duplicates']}"
            )

        saved = get_api_data(
            "/anomalies/saved",
            {"metric": metric, "limit": 100},
        )
        saved_df = pd.DataFrame(saved)

        st.subheader("Saved Anomalies")
        st.metric("Saved in Database", len(saved_df))

        if not saved_df.empty:
            display_cols = [
                "timestamp",
                "sensor_id",
                "metric",
                "value",
                "z_score",
                "severity",
                "reason",
                "detected_at",
            ]
            display_cols = [
                c for c in display_cols if c in saved_df.columns
            ]
            st.dataframe(
                saved_df[display_cols],
                hide_index=True,
            )
        else:
            empty_message("No saved anomalies for this metric.")

        st.subheader("Alert Severity")

        if df.empty:
            counts = {"HIGH": 0, "MEDIUM": 0, "NORMAL": 0}
        else:
            counts = (
                df["severity"]
                .value_counts()
                .to_dict()
            )

        c1, c2, c3 = st.columns(3)
        c1.metric("🔴 High", counts.get("HIGH", 0))
        c2.metric("🟠 Medium", counts.get("MEDIUM", 0))
        c3.metric("🟢 Normal", counts.get("NORMAL", 0))

        severity_df = pd.DataFrame({
            "Severity": ["HIGH", "MEDIUM", "NORMAL"],
            "Count": [
                counts.get("HIGH", 0),
                counts.get("MEDIUM", 0),
                counts.get("NORMAL", 0),
            ],
        })

        fig = px.bar(
            severity_df,
            x="Severity",
            y="Count",
            text="Count",
            title="Anomalies by Severity",
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")

        st.subheader("Anomaly Trend")

        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df["z_score"] = pd.to_numeric(df["z_score"])
            df = df.sort_values("timestamp")

            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=df["timestamp"],
                    y=df["z_score"],
                    mode="lines+markers",
                    name="Z-Score",
                )
            )
            fig.add_hline(
                y=threshold,
                line_dash="dash",
                annotation_text=f"Threshold = {threshold}",
            )
            fig.add_hline(
                y=-threshold,
                line_dash="dash",
                annotation_text=f"-Threshold = {-threshold}",
            )
            fig.update_layout(
                height=450,
                xaxis_title="Timestamp",
                yaxis_title="Z-Score",
                hovermode="x unified",
            )
            st.plotly_chart(fig, width="stretch")

            st.subheader("Detected Anomalies")
            st.dataframe(df,
                hide_index=True,
            )
        else:
            empty_message("No anomalies detected for the selected metric.")

        with st.expander("View Detection API Response"):
            st.json(anomaly_data)

    except Exception as exc:
        st.error(f"Anomaly analytics error: {exc}")


# ============================================================
# FORECAST + RISK
# ============================================================

elif page == "Forecast & Risk":
    st.header("🔮 Forecast & Risk")
    st.write(
        "Forecast future daily energy demand and classify forecast risk."
    )

    days = st.slider(
        "Forecast Horizon (days)",
        min_value=1,
        max_value=30,
        value=7,
    )

    try:
        result = get_api_data(
            "/forecast/risk",
            {"days": days},
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric(
            "Historical Avg",
            f"{result['historical_average_energy_kwh']:.2f} kWh",
        )
        c2.metric(
            "Historical Std",
            f"{result['historical_std_energy_kwh']:.2f} kWh",
        )
        c3.metric(
            "Historical Anomalies",
            result["anomaly_summary"]["total_anomalies"],
        )
        c4.metric(
            "Alert Level",
            result["alert"]["level"],
        )

        alert = result["alert"]
        if alert["level"] == "CRITICAL":
            st.error(alert["message"])
        elif alert["level"] == "WARNING":
            st.warning(alert["message"])
        else:
            st.success(alert["message"])

        forecast = pd.DataFrame(result.get("forecast", []))

        if forecast.empty:
            empty_message(
                "No forecast data returned. "
                "Ensure at least 12 historical days exist and "
                "the forecast model has been trained."
            )
        else:
            forecast["date"] = pd.to_datetime(forecast["date"])

            st.subheader("Future Energy Forecast")

            fig = px.line(
                forecast,
                x="date",
                y="predicted_energy_kwh",
                markers=True,
                title="Predicted Daily Energy Consumption",
            )
            fig.update_layout(
                height=450,
                xaxis_title="Date",
                yaxis_title="Predicted Energy (kWh)",
            )
            st.plotly_chart(fig, width="stretch")

            st.subheader("Forecast Risk")

            risk_counts = (
                forecast["risk_level"]
                .value_counts()
                .reindex(
                    ["HIGH", "MODERATE", "NORMAL"],
                    fill_value=0,
                )
            )

            c1, c2, c3 = st.columns(3)
            c1.metric("High Risk Days", int(risk_counts["HIGH"]))
            c2.metric("Moderate Risk Days", int(risk_counts["MODERATE"]))
            c3.metric("Normal Days", int(risk_counts["NORMAL"]))

            display_cols = [
                "date",
                "predicted_energy_kwh",
                "temperature",
                "humidity",
                "occupancy",
                "risk_level",
                "forecast_z_score",
            ]

            st.dataframe(
                forecast[display_cols],
                hide_index=True,
            )

            st.divider()
            st.subheader("Production Model Evaluation")

            try:
                production = get_api_data(
                    "/forecast/production-evaluation"
                )

                p1, p2, p3, p4 = st.columns(4)
                p1.metric("Model", production.get("model", "-"))
                p2.metric(
                    "MAE",
                    f"{production.get('mae_kwh', 0):.2f} kWh"
                )
                p3.metric(
                    "RMSE",
                    f"{production.get('rmse_kwh', 0):.2f} kWh"
                )
                p4.metric(
                    "R² Score",
                    f"{production.get('r2_score', 0):.3f}"
                )

                st.caption(
                    f"Chronological evaluation: "
                    f"{production.get('training_days', 0)} training days / "
                    f"{production.get('testing_days', 0)} testing days"
                )
            except requests.HTTPError:
                st.info(
                    "Production model evaluation is unavailable. "
                    "Run the forecast training step first."
                )

        with st.expander("View Forecast/Risk API Response"):
            st.json(result)

    except requests.HTTPError as exc:
        detail = ""
        try:
            detail = exc.response.json().get("detail", "")
        except Exception:
            pass
        st.error(
            f"Forecast API error: {detail or exc}. "
            "If the model is missing, run the training command shown below."
        )
        st.code(
            "python -m etl.train_forecast_model",
            language="bash",
        )
    except Exception as exc:
        st.error(f"Forecast & Risk error: {exc}")
