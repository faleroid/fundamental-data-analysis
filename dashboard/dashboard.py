from pathlib import Path
import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="Guanyuan Air Quality",
    layout="wide",
)

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "data.csv"
POLLUTANTS = ["PM2.5", "PM10", "CO", "NO2"]
MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    data = pd.read_csv(path)
    numeric_columns = [
        "PM2.5", "PM10", "SO2", "NO2", "CO", "O3",
        "TEMP", "PRES", "DEWP", "RAIN", "WSPM",
    ]
    for column in numeric_columns:
        if column in data.columns:
            data[column] = data[column].interpolate(
                method="linear", limit_direction="forward"
            )
    if "wd" in data.columns:
        data["wd"] = data["wd"].ffill()

    data["datetime"] = pd.to_datetime(data[["year", "month", "day", "hour"]])
    data["day_type"] = data["datetime"].dt.dayofweek.map(
        lambda day: "Weekend" if day >= 5 else "Weekday"
    )
    data["season"] = data["month"].map(
        lambda month: (
            "Spring" if month in (3, 4, 5)
            else "Summer" if month in (6, 7, 8)
            else "Autumn" if month in (9, 10, 11)
            else "Winter"
        )
    )
    return data


def render_metrics(data: pd.DataFrame, selected_years: list, all_years: list) -> None:
    columns = st.columns(4)
    columns[0].metric("Average PM2.5", f"{data['PM2.5'].mean():,.1f} µg/m³")
    columns[1].metric("Average PM10", f"{data['PM10'].mean():,.1f} µg/m³")
    columns[2].metric("Years selected", f"{len(selected_years)} of {len(all_years)}")
    columns[3].metric("Selected observations", f"{len(data):,}")


st.title("Guanyuan Air Quality Dashboard")
st.caption(
    "Explore pollutant concentrations at the Guanyuan monitoring station in Beijing "
    "using the PRSA dataset. Data covers March 2013 through February 2017."
)

if not DATA_PATH.is_file():
    st.error(
        "Dataset not found. Make sure data/data.csv is included in the repository "
        "and pushed to the branch deployed by Streamlit Cloud."
    )
    st.stop()

df = load_data(DATA_PATH)
years = sorted(df["year"].dropna().astype(int).unique().tolist())

with st.sidebar:
    st.header("Data filters")

    if "filter_years" not in st.session_state:
        st.session_state.filter_years = years.copy()
    if "filter_days" not in st.session_state:
        st.session_state.filter_days = ["Weekday", "Weekend"]

    st.markdown("**Time period**")
    selected_years = st.multiselect(
        "Years", years, key="filter_years", label_visibility="collapsed"
    )
    st.caption(f"{len(selected_years)} of {len(years)} years selected")

    st.markdown("**Day type**")
    selected_days = st.multiselect(
        "Choose one or both day types",
        ["Weekday", "Weekend"],
        key="filter_days",
    )

filtered = df[df["year"].isin(selected_years) & df["day_type"].isin(selected_days)]
if filtered.empty:
    st.warning("No data matches the selected filters.")
    st.stop()

render_metrics(filtered, selected_years, years)

tab_month, tab_day, tab_data = st.tabs(
    ["Monthly trends", "Weekday & hourly patterns", "Data"]
)

with tab_month:
    st.subheader("Monthly average PM2.5 and PM10")
    monthly = filtered.groupby("month", as_index=False)[["PM2.5", "PM10"]].mean()
    monthly["Month"] = monthly["month"].map(lambda month: MONTH_NAMES[int(month) - 1])
    metric = st.selectbox("Pollutant", ["PM2.5", "PM10"], key="monthly_pollutant")
    chart_data = monthly.set_index("month")[[metric]].rename(
        columns={metric: "Average"}
    )
    st.line_chart(
        chart_data,
        y="Average",
        x_label="Month (1 = Jan, 12 = Dec)",
        y_label="Average concentration (µg/m³)",
    )
    peak = monthly.loc[monthly[metric].idxmax()]
    low = monthly.loc[monthly[metric].idxmin()]
    st.caption(
        f"With current filters, {metric} is highest in {peak['Month']} "
        f"({peak[metric]:.1f} µg/m³) and lowest in {low['Month']} "
        f"({low[metric]:.1f} µg/m³). Monthly averages show a trend and should not "
        "be compared directly with daily exposure guidelines."
    )

with tab_day:
    st.subheader("Weekday vs. weekend comparison")
    selected_pollutants = st.multiselect(
        "Pollutants to compare", POLLUTANTS, default=POLLUTANTS
    )
    if selected_pollutants:
        day_avg = filtered.groupby("day_type")[selected_pollutants].mean().reindex(
            ["Weekday", "Weekend"]
        )
        st.bar_chart(day_avg.T, y_label="Average concentration (µg/m³)")

        pollutant_hour = st.selectbox(
            "Hourly pattern", selected_pollutants, key="hourly_pollutant"
        )
        hourly = filtered.groupby(["hour", "day_type"])[pollutant_hour].mean().unstack("day_type")
        st.line_chart(hourly, y_label="Average concentration (µg/m³)")
        st.caption("Use 07:00–09:00 and 17:00–19:00 as rush-hour windows when reading this chart.")
    else:
        st.info("Select at least one pollutant to display the charts.")

with tab_data:
    st.subheader("Cleaned data preview")
    st.dataframe(
        filtered.sort_values("datetime").drop(columns=["datetime", "day_type", "season"])
        .head(500), use_container_width=True, hide_index=True
    )
    st.caption(f"Showing up to 500 of {len(filtered):,} filtered rows.")

st.divider()
st.markdown(
    "**Experiment summary:** PM2.5 tends to rise during colder months, "
    "while PM10 shows a different seasonal pattern. Hourly charts help compare "
    "traffic-related pollutants (CO and NO2₂) with particulates. Results from "
    "a single station without weather controls show patterns, not proof of causation."
)
