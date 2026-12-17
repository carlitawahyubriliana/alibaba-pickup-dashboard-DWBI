
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="LaDe-P Analytics",
    page_icon="📦",
    layout="wide"
)

BASE = Path(__file__).resolve().parent

# =====================================
# LOAD DATA
# =====================================

@st.cache_data
def load_data():

    descriptive = pd.read_csv(
        BASE / "dashboard_descriptive.csv"
    )

    predictive = pd.read_csv(
        BASE / "dashboard_predictive.csv"
    )

    evaluation = pd.read_csv(
        BASE / "model_evaluation.csv"
    )

    importance = pd.read_csv(
        BASE / "feature_importance.csv"
    )

    courier = pd.read_csv(
        BASE / "courier_performance.csv"
    )

    cm = pd.read_csv(
        BASE / "confusion_matrix.csv",
        index_col=0
    )

    return (
        descriptive,
        predictive,
        evaluation,
        importance,
        courier,
        cm
    )


df, pred, evaluation, importance, courier, cm = load_data()

df["full_date"] = pd.to_datetime(df["full_date"])

pred["accept_date"] = pd.to_datetime(pred["accept_date"])

# =====================================
# SIDEBAR
# =====================================

st.sidebar.title("📦 LaDe-P")

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Operational Analytics",
        "Predictive Analytics"
    ]
)

st.sidebar.divider()

cities = sorted(df["city"].dropna().unique())

selected_city = st.sidebar.multiselect(
    "Pilih Kota",
    options=cities,
    default=cities
)

data = df[df["city"].isin(selected_city)].copy()

prediction = pred[
    pred["city"].isin(selected_city)
].copy()

if data.empty:
    st.warning("Silakan pilih minimal satu kota.")
    st.stop()

# =====================================
# KPI CALCULATION
# =====================================

total = data["total_pickup"].sum()

on_time = (
    data["total_on_time"].sum() / total
) * 100

late = (
    data["total_late"].sum() / total
) * 100

response = data["total_response"].sum() / total

delay = data["total_delay"].sum() / total

total_pred = prediction["total_prediction"].sum()

pred_rate = (
    prediction["predicted_late"].sum()
    / total_pred * 100
    if total_pred > 0 else None
)

# =====================================
# KPI CARD FUNCTION
# =====================================

def kpi_card(title, value, target, unit, higher=False):

    if value is None:
        st.metric(title, "N/A")
        st.caption("Data testing tidak tersedia")
        return

    achieved = (
        value >= target if higher
        else value <= target
    )

    st.metric(title, f"{value:.2f} {unit}")

    operator = "≥" if higher else "≤"

    st.caption(f"Target {operator} {target} {unit}")

    if achieved:
        st.success("Tercapai")
    else:
        st.error("Tidak Tercapai")


# =====================================
# PAGE 1 - EXECUTIVE OVERVIEW
# =====================================

if page == "Executive Overview":

    st.title("📦 Pickup Performance Dashboard")

    st.caption("LaDe-P | Internal Business Process")

    st.subheader("KPI Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        kpi_card(
            "On-Time Pickup Rate",
            on_time, 90, "%", True
        )

    with col2:
        kpi_card(
            "Average Response Time",
            response, 15, "min"
        )

    with col3:
        kpi_card(
            "Late Pickup Rate",
            late, 10, "%"
        )

    col4, col5 = st.columns(2)

    with col4:
        kpi_card(
            "Average Pickup Delay",
            delay, 5, "min"
        )

    with col5:
        kpi_card(
            "Predicted Late Pickup Rate",
            pred_rate, 10, "%"
        )

    st.caption(
        "KPI prediktif menggunakan periode testing. "
        "KPI deskriptif menggunakan seluruh periode."
    )

    st.divider()

    st.metric("Total Pickup", f"{total:,.0f}")

    left, right = st.columns(2)

    with left:

        daily = (
            data.groupby("full_date")["total_pickup"]
            .sum()
            .reset_index()
        )

        fig = px.line(
            daily,
            x="full_date",
            y="total_pickup",
            title="Daily Pickup Trend"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        status = pd.DataFrame({

            "Status": [
                "Early",
                "On Time",
                "Late"
            ],

            "Total": [
                data["total_early"].sum(),
                data["total_on_time"].sum(),
                data["total_late"].sum()
            ]
        })

        fig = px.pie(
            status,
            names="Status",
            values="Total",
            hole=0.5,
            title="Pickup Status Distribution",
            color="Status",
            color_discrete_map={
                "Early": "#F59E0B",
                "On Time": "#10B981",
                "Late": "#EF4444"
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# =====================================
# PAGE 2 - OPERATIONAL ANALYTICS
# =====================================

elif page == "Operational Analytics":

    st.title("Operational Analytics")

    city_data = (
        data.groupby("city")["total_pickup"]
        .sum()
        .reset_index()
    )

    fig = px.bar(
        city_data,
        x="city",
        y="total_pickup",
        color="city",
        title="Pickup Volume by City"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    hourly = (
        data.groupby("accept_hour")
        [["total_pickup", "total_late"]]
        .sum()
        .reset_index()
    )

    hourly["late_rate"] = (
        hourly["total_late"]
        / hourly["total_pickup"]
    ) * 100

    fig = px.line(
        hourly,
        x="accept_hour",
        y="late_rate",
        markers=True,
        title="Late Pickup Rate by Hour (%)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    aoi = (
        data.groupby("aoi_type")
        [["total_pickup", "total_late"]]
        .sum()
        .reset_index()
    )

    aoi["late_rate"] = (
        aoi["total_late"]
        / aoi["total_pickup"]
    ) * 100

    fig = px.bar(
        aoi,
        x="aoi_type",
        y="late_rate",
        title="Late Pickup Rate by AOI Type (%)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Courier Performance")

    courier_data = courier[
        courier["city"].isin(selected_city)
    ]

    st.dataframe(
        courier_data.sort_values(
            "total_pickup",
            ascending=False
        ),
        use_container_width=True
    )


# =====================================
# PAGE 3 - PREDICTIVE ANALYTICS
# =====================================

elif page == "Predictive Analytics":

    st.title("Predictive Analytics")

    st.subheader("Random Forest Classification")

    st.caption(
        "Evaluasi model menggunakan seluruh data testing."
    )

    cols = st.columns(4)

    for i, row in evaluation.reset_index(drop=True).iterrows():

        cols[i].metric(
            row["Metric"],
            f"{row['Value'] * 100:.2f}%"
        )

    st.divider()

    if total_pred > 0:

        actual_rate = (
            prediction["actual_late"].sum()
            / total_pred * 100
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Predicted Late Rate",
            f"{pred_rate:.2f}%"
        )

        col2.metric(
            "Actual Late Rate",
            f"{actual_rate:.2f}%"
        )

        trend = (
            prediction.groupby("accept_date")
            [["total_prediction",
              "predicted_late",
              "actual_late"]]
            .sum()
            .reset_index()
        )

        trend["Predicted (%)"] = (
            trend["predicted_late"]
            / trend["total_prediction"] * 100
        )

        trend["Actual (%)"] = (
            trend["actual_late"]
            / trend["total_prediction"] * 100
        )

        fig = px.line(
            trend,
            x="accept_date",
            y=["Predicted (%)", "Actual (%)"],
            title="Actual vs Predicted Late Rate"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:
        st.info("Data prediksi tidak tersedia untuk kota ini.")

    fig = px.imshow(
        cm.values,
        x=["Not Late", "Late"],
        y=["Not Late", "Late"],
        text_auto=True,
        color_continuous_scale="Blues",
        labels={
            "x": "Predicted",
            "y": "Actual"
        },
        title="Confusion Matrix"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    top_features = (
        importance.nlargest(10, "Importance")
        .sort_values("Importance")
    )

    fig = px.bar(
        top_features,
        x="Importance",
        y="Feature",
        orientation="h",
        title="Top 10 Feature Importance"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )
