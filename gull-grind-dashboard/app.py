import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import statsmodels.api as sm
from pathlib import Path


# --------------------------------------------------
# CLEAN UP COLUMN NAMES FOR DISPLAY
# --------------------------------------------------

def clean_column_names(df):
    # Replace underscores with spaces and capitalize words.
    # This only changes how column names appear in tables.
    return df.rename(
        columns=lambda col: col.replace("_", " ").title()
    )


st.set_page_config(
    page_title="Gull & Grind Dashboard",
    page_icon="☕",
    layout="wide")

st.title("Gull & Grind Café & Creamery")
st.subheader("Sales Performance Dashboard")

# Loadung datasets
DATA_DIR = Path("data")

@st.cache_data
def load_data():
    sales = pd.read_csv(DATA_DIR / "gull_grind_daily_sales.csv")
    stores = pd.read_csv(DATA_DIR / "gull_grind_stores.csv")
    calendar = pd.read_csv(DATA_DIR / "gull_grind_calendar_2026.csv")

    sales["date"] = pd.to_datetime(sales["date"])
    calendar["date"] = pd.to_datetime(calendar["date"])

    return sales, stores, calendar


sales, stores, calendar = load_data()


# --------------------------------------------------
# SIDEBAR CONTROLS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

# Allows the user to select individual stores
store_options = stores["store_name"].tolist()

selected_stores = st.sidebar.multiselect(
    "Select Stores",
    options=store_options,
    default=store_options
)

# Allow the user to choose a date range
min_date = sales["date"].min().date()
max_date = sales["date"].max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Choose which sales measure to display
measure = st.sidebar.selectbox(
    "Select Sales Measure",
    [
        "total_sales",
        "customers",
        "coffee_sales",
        "ice_cream_sales",
        "food_sales"
    ],
    format_func=lambda x: x.replace("_", " ").title()
)

# Translate column names into readable labels
measure_labels = {
    "total_sales": "Total Sales ($)",
    "customers": "Customers",
    "coffee_sales": "Coffee Sales ($)",
    "ice_cream_sales": "Ice Cream Sales ($)",
    "food_sales": "Food Sales ($)"
}

# --------------------------------------------------
# FILTER HISTORICAL DATA
# --------------------------------------------------

# Match selected store names to the historical dataset
filtered = sales[
    sales["store_name"].isin(selected_stores)
].copy()

# Apply the selected date range
if len(date_range) == 2:
    start_date, end_date = date_range

    filtered = filtered[
        (filtered["date"].dt.date >= start_date) &
        (filtered["date"].dt.date <= end_date)
    ]

# Stop the dashboard if no stores are selected.
if filtered.empty:
    st.warning("No data available. Please select at least one store and a valid date range.")
    st.stop()

# --------------------------------------------------
# OVERVIEW METRICS
# --------------------------------------------------

st.header("Business Overview")

# Only use open days when calculating business averages
open_data = filtered[filtered["open"] == 1].copy()

# Calculate the main performance measures
total_sales = filtered["total_sales"].sum()
total_customers = filtered["customers"].sum()

# Avoid dividing by zero when there are no customers
sales_per_customer = (
    total_sales / total_customers
    if total_customers > 0 else 0
)

total_staff_hours = open_data["staff_hours"].sum()

customers_per_hour = (
    total_customers / total_staff_hours
    if total_staff_hours > 0 else 0
)

# Display the four key business metrics
col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Sales", f"${total_sales:,.2f}")
col2.metric("Total Customers", f"{total_customers:,.0f}")
col3.metric("Sales per Customer", f"${sales_per_customer:,.2f}")
col4.metric("Customers per Staff Hour", f"{customers_per_hour:.2f}")


# --------------------------------------------------
# YEAR-OVER-YEAR SALES COMPARISON
# --------------------------------------------------

st.subheader("Year-over-Year Sales Comparison")

# Identify the dates currently selected in the dashboard.
selected_start = filtered["date"].min()
selected_end = filtered["date"].max()

# Compare the selected period with the same dates one year earlier.
previous_start = selected_start - pd.DateOffset(years=1)
previous_end = selected_end - pd.DateOffset(years=1)

# Get historical sales from the previous year
# using the selected store names.
previous_year_data = sales[
    (sales["date"] >= previous_start) &
    (sales["date"] <= previous_end) &
    (sales["store_name"].isin(selected_stores))
]

# Calculate sales for both periods.
current_period_sales = filtered["total_sales"].sum()
previous_period_sales = previous_year_data["total_sales"].sum()

# Calculate the percentage change.
if previous_period_sales > 0:
    sales_change = (
        (current_period_sales - previous_period_sales)
        / previous_period_sales
    ) * 100
else:
    sales_change = 0

# Display the comparison.
col1, col2, col3 = st.columns(3)

col1.metric(
    "Selected Period Sales",
    f"${current_period_sales:,.2f}"
)

col2.metric(
    "Previous Year Sales",
    f"${previous_period_sales:,.2f}"
)

col3.metric(
    "Year-over-Year Change",
    f"{sales_change:.2f}%"
)


# --------------------------------------------------
# STORE LOCATION MAP
# --------------------------------------------------

st.subheader("Gull & Grind Store Locations")

# Keep stores with valid geographic coordinates.
map_data = stores.dropna(
    subset=["latitude", "longitude"]
).copy()

# Create the interactive map.
fig_map = px.scatter_map(
    map_data,
    lat="latitude",
    lon="longitude",
    hover_name="store_name",
    hover_data=["area", "store_type"],
    zoom=10.5,
    height=600,
    title="Gull & Grind Locations Across Southern Ontario"
)

# Make store markers larger and easier to identify.
fig_map.update_traces(
    marker=dict(
        size=30,
        opacity=0.9
    )
)

# Use CARTO Voyager as the map background.
fig_map.update_layout(
    map_style="carto-voyager",

    # Centre the map around the Niagara and Greater Toronto regions.
    map_center={
        "lat": 43.185,
        "lon": -79.1
    },

    margin={"r": 0, "t": 40, "l": 0, "b": 0}
)

# Display the map.
st.plotly_chart(
    fig_map,
    use_container_width=True
)

# --------------------------------------------------
# SALES BY STORE
# --------------------------------------------------

st.header("Sales Performance by Store")

# Group historical sales by store
store_sales = (
    filtered.groupby("store_name")["total_sales"]
    .sum()
    .reset_index()
)

# Display an interactive bar chart
st.bar_chart(
    store_sales,
    x="store_name",
    y="total_sales",
    x_label="Store",
    y_label="Total Sales ($)"
)

st.caption(
    "This chart compares total sales across the selected stores "
    "during the selected date range."
)

# --------------------------------------------------
# SELECTED SALES MEASURE
# --------------------------------------------------

st.header("Selected Sales Measure")

# Calculate the selected measure by store
measure_data = (
    filtered.groupby("store_name")[measure]
    .sum()
    .reset_index()
)

# Rename the column for a readable chart
measure_data.columns = ["Store", measure_labels[measure]]

# Display the selected measure
st.bar_chart(
    measure_data,
    x="Store",
    y=measure_labels[measure]
)

st.caption(
    "Use the sidebar to change the sales measure and compare "
    "different stores."
)

# --------------------------------------------------
# SALES TRENDS
# --------------------------------------------------

st.header("Sales Trends")

# Let the user choose how frequently sales are displayed
trend_frequency = st.selectbox(
    "Choose Time Period",
    ["Daily", "Weekly", "Monthly"]
)

# Choose the measure to display
trend_measure = st.selectbox(
    "Choose Trend Measure",
    [
        "total_sales",
        "customers",
        "coffee_sales",
        "ice_cream_sales",
        "food_sales"
    ],
    format_func=lambda x: x.replace("_", " ").title(),
    key="trend_measure"
)

# Convert the selected measure into a readable chart label
trend_labels = {
    "total_sales": "Total Sales ($)",
    "customers": "Customers",
    "coffee_sales": "Coffee Sales ($)",
    "ice_cream_sales": "Ice Cream Sales ($)",
    "food_sales": "Food Sales ($)"
}

# Create a copy of the filtered historical data
trend_data = filtered.copy()

# Remove closed days when examining average daily performance
# Sales totals remain unchanged because closed days have zero sales
trend_data = trend_data[trend_data["open"] == 1]

# Set the date as the index so Pandas can group dates
trend_data = trend_data.set_index("date")

# Select the appropriate time grouping
if trend_frequency == "Daily":
    frequency = "D"

elif trend_frequency == "Weekly":
    frequency = "W-MON"

else:
    frequency = "MS"

# Group sales by store and selected time period
trend_results = (
    trend_data
    .groupby("store_name")[trend_measure]
    .resample(frequency)
    .sum()
    .reset_index()
)

# Convert the results into a format suitable for a line chart
trend_chart = trend_results.pivot(
    index="date",
    columns="store_name",
    values=trend_measure
)

# Display the interactive sales trend chart
st.line_chart(
    trend_chart,
    x_label="Date",
    y_label=trend_labels[trend_measure]
)

st.caption(
    "Each line represents one store. Higher values indicate "
    "greater sales or customer activity during that period."
)

# Display the underlying trend data
with st.expander("View Trend Data"):
    st.dataframe(clean_column_names(trend_results))

# --------------------------------------------------
# SALES PATTERNS
# --------------------------------------------------

st.header("Sales Patterns")

# Only include open days when calculating average sales
pattern_data = filtered[filtered["open"] == 1].copy()

# Create useful calendar columns from the date
pattern_data["Day of Week"] = pattern_data["date"].dt.day_name()
pattern_data["Month"] = pattern_data["date"].dt.month_name()

# --------------------------------------------------
# DAY OF WEEK
# --------------------------------------------------

st.subheader("Sales by Day of Week")

# Calculate average sales for each weekday
weekday_sales = (
    pattern_data.groupby("Day of Week")["total_sales"]
    .mean()
    .reindex([
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ])
)

st.bar_chart(
    weekday_sales,
    x_label="Day of Week",
    y_label="Average Sales ($)"
)

st.caption(
    "This chart shows average sales on open days for each weekday."
)

# --------------------------------------------------
# MONTHLY PATTERNS
# --------------------------------------------------

st.subheader("Sales by Month")

# Calculate average sales for each month
monthly_sales = (
    pattern_data.groupby("Month")["total_sales"]
    .mean()
    .reindex([
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ])
)

st.bar_chart(
    monthly_sales,
    x_label="Month",
    y_label="Average Sales ($)"
)

st.caption(
    "This chart identifies seasonal changes in average open-day sales."
)

# --------------------------------------------------
# HOLIDAY PATTERNS
# --------------------------------------------------

st.subheader("Sales on Holidays")

# Separate holiday sales from ordinary days
holiday_data = pattern_data.copy()

holiday_data["Holiday Type"] = np.where(
    holiday_data["holiday"].notna() &
    (holiday_data["holiday"] != ""),
    holiday_data["holiday"],
    "Non-Holiday"
)

# Calculate average sales for each holiday category
holiday_sales = (
    holiday_data.groupby("Holiday Type")["total_sales"]
    .mean()
    .sort_values(ascending=False)
)

st.bar_chart(
    holiday_sales,
    x_label="Holiday",
    y_label="Average Sales ($)"
)

st.caption(
    "Compare average open-day sales on holidays with ordinary days."
)

# --------------------------------------------------
# FESTIVAL PATTERNS
# --------------------------------------------------

st.subheader("Sales During Local Festivals")

festival_data = pattern_data.copy()

# Identify festival days and ordinary days
festival_data["Festival"] = np.where(
    festival_data["event"].notna() &
    (festival_data["event"] != ""),
    festival_data["event"],
    "No Festival"
)

# Calculate average sales during each event
festival_sales = (
    festival_data.groupby("Festival")["total_sales"]
    .mean()
    .sort_values(ascending=False)
)

st.bar_chart(
    festival_sales,
    x_label="Festival",
    y_label="Average Sales ($)"
)

st.caption(
    "This chart compares average sales during regional festivals."
)

# --------------------------------------------------
# BROCK UNIVERSITY CALENDAR
# --------------------------------------------------

st.subheader("Sales by Brock Academic Session")

# Compare sales during different academic periods
brock_sales = (
    pattern_data.groupby("brock_session")["total_sales"]
    .mean()
    .sort_values(ascending=False)
)

st.bar_chart(
    brock_sales,
    x_label="Academic Session",
    y_label="Average Sales ($)"
)

st.caption(
    "Compare average open-day sales during classes, exams, "
    "reading week, summer session and breaks."
)

# --------------------------------------------------
# WEATHER ANALYSIS
# --------------------------------------------------

st.header("Weather Analysis")

# Only use days when stores were open
weather_data = filtered[filtered["open"] == 1].copy()

# Remove rows with missing weather or sales information
weather_data = weather_data.dropna(
    subset=["temp_high_c", "precip_mm", "total_sales"]
)

# --------------------------------------------------
# TEMPERATURE CONTROL
# --------------------------------------------------

st.subheader("Temperature and Sales")

# Allow the user to select a temperature range
min_temp = float(weather_data["temp_high_c"].min())
max_temp = float(weather_data["temp_high_c"].max())

temperature_range = st.slider(
    "Select Temperature Range (°C)",
    min_value=min_temp,
    max_value=max_temp,
    value=(min_temp, max_temp)
)

# Filter records using the selected temperature range
temperature_data = weather_data[
    (weather_data["temp_high_c"] >= temperature_range[0]) &
    (weather_data["temp_high_c"] <= temperature_range[1])
]

# Compare temperature and sales using a scatter plot
fig_temp = px.scatter(
    temperature_data,
    x="temp_high_c",
    y="total_sales",
    color="store_name",
    labels={
        "temp_high_c": "Daily High Temperature (°C)",
        "total_sales": "Total Sales (CAD)",
        "store_name": "Store"
    },
    title="Temperature and Daily Sales"
)

st.plotly_chart(fig_temp, use_container_width=True)

st.caption(
    "Each point represents one open store-day. Look for changes "
    "in sales as temperature increases."
)

# --------------------------------------------------
# RAINFALL ANALYSIS
# --------------------------------------------------

st.subheader("Rainy Days vs Dry Days")

# Classify days based on recorded precipitation
weather_data["Rain Category"] = np.where(
    weather_data["precip_mm"] > 0,
    "Rainy",
    "Dry"
)

# Calculate average sales for rainy and dry days
rain_sales = (
    weather_data.groupby(["store_name", "Rain Category"])["total_sales"]
    .mean()
    .reset_index()
)

fig_rain = px.bar(
    rain_sales,
    x="store_name",
    y="total_sales",
    color="Rain Category",
    barmode="group",
    labels={
        "store_name": "Store",
        "total_sales": "Average Sales (CAD)"
    },
    title="Average Sales on Rainy and Dry Days"
)

st.plotly_chart(fig_rain, use_container_width=True)

st.caption(
    "Compare average open-day sales on rainy and dry days "
    "for each store."
)

# --------------------------------------------------
# WEATHER AND PRODUCT CATEGORIES
# --------------------------------------------------

st.subheader("Weather and Product Sales")

# Allow the user to select a product category
weather_product = st.selectbox(
    "Choose Product Category",
    [
        "coffee_sales",
        "ice_cream_sales",
        "food_sales"
    ],
    format_func=lambda x: x.replace("_", " ").title(),
    key="weather_product"
)

# Calculate average product sales by temperature
product_weather = (
    weather_data.groupby("temp_high_c")[weather_product]
    .mean()
    .reset_index()
)

fig_product = px.scatter(
    product_weather,
    x="temp_high_c",
    y=weather_product,
    labels={
        "temp_high_c": "Daily High Temperature (°C)",
        weather_product: "Average Product Sales (CAD)"
    },
    title="Temperature and Product Sales"
)

st.plotly_chart(fig_product, use_container_width=True)

st.caption(
    "This chart examines whether product sales change "
    "at different temperatures."
)

# --------------------------------------------------
# EFFICIENCY ANALYSIS
# --------------------------------------------------

st.header("Efficiency Analysis")

# Only include days when stores were open
efficiency_data = filtered[filtered["open"] == 1].copy()

# Remove records missing information needed for these calculations
efficiency_data = efficiency_data.dropna(
    subset=["total_sales", "customers", "staff_hours", "promo"]
)

# --------------------------------------------------
# SALES AND STAFF EFFICIENCY
# --------------------------------------------------

st.subheader("Sales and Staff Performance")

# Calculate sales generated per customer
efficiency_data["sales_per_customer"] = np.where(
    efficiency_data["customers"] > 0,
    efficiency_data["total_sales"] / efficiency_data["customers"],
    np.nan
)

# Calculate customers served per staff hour
efficiency_data["customers_per_staff_hour"] = np.where(
    efficiency_data["staff_hours"] > 0,
    efficiency_data["customers"] / efficiency_data["staff_hours"],
    np.nan
)

# Display average efficiency measures
col1, col2 = st.columns(2)

col1.metric(
    "Average Sales per Customer",
    f"${efficiency_data['sales_per_customer'].mean():.2f}"
)

col2.metric(
    "Average Customers per Staff Hour",
    f"{efficiency_data['customers_per_staff_hour'].mean():.2f}"
)

# Compare efficiency across stores
efficiency_by_store = (
    efficiency_data.groupby("store_name")[
        ["sales_per_customer", "customers_per_staff_hour"]
    ].mean().reset_index()
)
# Replace underscores with spaces in the table headings.
efficiency_by_store.columns = (
    efficiency_by_store.columns
    .str.replace("_", " ")
    .str.title()
)


st.dataframe(efficiency_by_store, use_container_width=True)

# --------------------------------------------------
# PROMOTION ANALYSIS
# --------------------------------------------------

st.subheader("Promotion Days vs Ordinary Days")

# Identify the weekday for each record
efficiency_data["weekday"] = efficiency_data["date"].dt.day_name()

# Calculate average sales for promotion and ordinary days,
# comparing the same weekdays within each store
promotion_comparison = (
    efficiency_data.groupby(
        ["store_name", "weekday", "promo"]
    )["total_sales"]
    .mean()
    .reset_index()
)
# Convert promotion values into readable legend labels.
promotion_comparison["promo"] = promotion_comparison["promo"].map({
    0: "Non-Promo Day",
    1: "Promo Day"
})

# Create a chart comparing promotion and ordinary days
# Create five separate store charts comparing promotion
# days with ordinary days.
fig_promo = px.bar(
    promotion_comparison,
    x="weekday",
    y="total_sales",
color="promo",
color_discrete_map={
    "Non-Promo Day": "white",
    "Promo Day": "steelblue"
}, 
    barmode="group",
    facet_col="store_name",
    facet_col_wrap=2,

    # Add spacing between the individual store charts.
    facet_col_spacing=0.12,
    facet_row_spacing=0.18,

    labels={
        "weekday": "Day of Week",
        "total_sales": "Average Sales ($)",
        "promo": "Promotion"
    },
    title="Promotion Days vs Ordinary Days by Store"
)

# Make the store names in the chart titles readable.
fig_promo.for_each_annotation(
    lambda a: a.update(
        text=a.text.split("=")[-1].replace("_", " ").title()
    )
)

# Use one shared Y-axis title to prevent overlapping labels.
fig_promo.update_yaxes(
    title_text="Average Sales ($)"
)



# Improve spacing, chart height and weekday labels.
# Improve spacing and chart height.
fig_promo.update_layout(
    height=1000,
    margin=dict(l=100, r=40, t=100, b=100),
    legend_title_text="Promotion Status"
)


fig_promo.update_xaxes(
    title_text="Day of Week",
    tickangle=-30
)

# Display the finished charts.
st.plotly_chart(fig_promo, use_container_width=True)

st.caption(
    "This comparison groups records by store and weekday. "
    "It helps examine whether promotion days are associated "
    "with higher average sales than ordinary days."
)

# --------------------------------------------------
# ABOUT THE DATA
# --------------------------------------------------

st.header("About the Data")

st.write(
    "This dashboard uses historical daily sales records from 2022 to 2025 "
    "and a planned operating calendar for 2026."
)

# --------------------------------------------------
# DATASET SUMMARY
# --------------------------------------------------

st.subheader("Dataset Summary")

col1, col2, col3 = st.columns(3)

col1.metric("Historical Records", len(sales))
col2.metric("Stores", stores["store_id"].nunique())
col3.metric("2026 Calendar Days", len(calendar))

# --------------------------------------------------
# MISSING VALUES
# --------------------------------------------------

st.subheader("Missing Values")

# Count missing values in the historical dataset
# Exclude holiday and event columns because blank entries
# can be expected when no holiday or event is occurring.
missing_values = sales.drop(
    columns=["holiday", "event"],
    errors="ignore"
).isna().sum()

missing_table = (
    missing_values[missing_values > 0]
    .rename("Missing Records")
    .reset_index()
)

# Make the original dataset column names easier to read.
missing_table.columns = ["Column", "Missing Records"]

missing_table["Column"] = (
    missing_table["Column"]
    .str.replace("_", " ")
    .str.title()
)
if missing_table.empty:
    st.success("No missing values were found in the historical dataset.")
else:
    st.write("The following columns contain missing values:")
    st.dataframe(missing_table, use_container_width=True)

st.caption(
    "Missing values are excluded from calculations that require the "
    "missing information. They are not automatically treated as zero. ")
st.caption(
    "Instances of missng data for events or holidays was removed as it created exagerrated missing data values."
)

# --------------------------------------------------
# CLOSED DAYS
# --------------------------------------------------

st.subheader("Store Closures")

# Count the number of recorded closed days for each store
closed_summary = (
    sales[sales["open"] == 0]
    .groupby("store_name")
    .size()
    .reset_index(name="Closed Days")
)
# Replace underscores with spaces in the table headings.
closed_summary.columns = (
    closed_summary.columns
    .str.replace("_", " ")
    .str.title()
)

st.dataframe(closed_summary, use_container_width=True)

st.write(
    "Closed days are recorded with zero customers, sales, and staff hours. "
    "They are excluded from open-day performance comparisons."
)

# --------------------------------------------------
# IMPORTANT DATA NOTES
# --------------------------------------------------

st.subheader("Important Notes")

st.markdown("""
- Historical sales cover 2022–2025.
- Port Dalhousie operates seasonally, from April to October.
- Niagara Falls opened on May 17, 2024.
- Prices increased by 3% on April 1, 2026.
- Weather information is shared across stores for each date.
- Missing information is handled separately from recorded zero values.
""")


# --------------------------------------------------
# 2026 SALES FORECAST
# --------------------------------------------------

st.header("2026 Sales Forecast")

st.write(
    "This section uses historical sales from 2022–2025 to estimate "
    "daily sales for each store in 2026."
)

# --------------------------------------------------
# PREPARE HISTORICAL DATA
# --------------------------------------------------

# Work with a separate copy of the historical sales data
forecast_history = sales.copy()

forecast_history["date"] = pd.to_datetime(
    forecast_history["date"]
)

# Only use open days with recorded sales to train the model
training_data = forecast_history[
    (forecast_history["open"] == 1) &
    (forecast_history["total_sales"].notna())
].copy()

# --------------------------------------------------
# ESTIMATE TYPICAL WEATHER
# --------------------------------------------------

# Weather is shared across stores, so keep one record per date
daily_weather = (
    forecast_history[
        ["date", "temp_high_c", "precip_mm"]
    ]
    .drop_duplicates("date")
    .copy()
)

# Extract month and day to calculate typical weather
daily_weather["month"] = daily_weather["date"].dt.month
daily_weather["day"] = daily_weather["date"].dt.day

# Calculate average temperature and precipitation
# for each calendar month and day across 2022–2025
weather_average = (
    daily_weather.groupby(["month", "day"])[
        ["temp_high_c", "precip_mm"]
    ]
    .mean()
    .reset_index()
)

# Also calculate monthly averages as a fallback
monthly_weather = (
    daily_weather.groupby("month")[
        ["temp_high_c", "precip_mm"]
    ]
    .mean()
)

# --------------------------------------------------
# PREPARE 2026 CALENDAR
# --------------------------------------------------

forecast_calendar = calendar.copy()

forecast_calendar["date"] = pd.to_datetime(
    forecast_calendar["date"]
)

# Add typical weather to each 2026 calendar date
forecast_calendar["month"] = (
    forecast_calendar["date"].dt.month
)

forecast_calendar["day"] = (
    forecast_calendar["date"].dt.day
)

forecast_calendar = forecast_calendar.merge(
    weather_average,
    on=["month", "day"],
    how="left"
)

# Fill any missing daily weather averages with monthly averages
for weather_column in ["temp_high_c", "precip_mm"]:

    forecast_calendar[weather_column] = (
        forecast_calendar[weather_column]
        .fillna(
            forecast_calendar["month"].map(
                monthly_weather[weather_column]
            )
        )
    )

    # Use the overall historical average as a final fallback
    forecast_calendar[weather_column] = (
        forecast_calendar[weather_column]
        .fillna(daily_weather[weather_column].mean())
    )

# --------------------------------------------------
# CREATE MODEL FEATURES
# --------------------------------------------------

# Add calendar information to the historical training data
training_data["year"] = training_data["date"].dt.year
training_data["month"] = training_data["date"].dt.month
training_data["weekday"] = (
    training_data["date"].dt.day_name()
)

# Add the same calendar information to the 2026 forecast data
forecast_calendar["year"] = forecast_calendar["date"].dt.year
forecast_calendar["weekday"] = (
    forecast_calendar["date"].dt.day_name()
)

# Identify the variables used to predict sales
categorical_columns = [
    "store_id",
    "month",
    "weekday",
    "holiday",
    "event",
    "brock_session",
    "promo"
]

numeric_columns = [
    "year",
    "temp_high_c",
    "precip_mm"
]

# Combine the historical and future features before creating
# dummy variables so both datasets use the same columns
training_features = training_data[
    categorical_columns + numeric_columns
].copy()

future_features = forecast_calendar[
    categorical_columns + numeric_columns
].copy()


# --------------------------------------------------
# PREPARE FEATURES FOR THE 2026 RIDGE FORECAST
# --------------------------------------------------

# Combine historical and future features so both use identical columns.
combined_features = pd.concat(
    [training_features, future_features],
    ignore_index=True
)

# Convert categories to text and handle missing values.
for column in categorical_columns:
    combined_features[column] = (
        combined_features[column]
        .fillna("Unknown")
        .astype(str)
        .replace({"": "Unknown", "nan": "Unknown"})
    )

# Fill missing numerical values using historical medians.
for column in numeric_columns:
    combined_features[column] = (
        pd.to_numeric(combined_features[column], errors="coerce")
        .fillna(training_data[column].median())
    )

# Add the same store-month interaction used in validation.
combined_features["store_month"] = (
    combined_features["store_id"]
    + "_month_"
    + combined_features["month"]
)

# Include the interaction as a categorical feature.
forecast_categorical_columns = (
    categorical_columns + ["store_month"]
)

# Convert categories into numerical columns.
combined_features = pd.get_dummies(
    combined_features,
    columns=forecast_categorical_columns,
    drop_first=True,
    dtype=float
)

# Separate historical and 2026 feature rows.
X_train = combined_features.iloc[
    :len(training_features)
].copy()

X_future = combined_features.iloc[
    len(training_features):
].copy()

# Prepare the sales values the model will learn.
y_train = training_data["total_sales"].astype(float).reset_index(drop=True)

# Reset indexes to keep rows aligned.
X_train = X_train.reset_index(drop=True)
X_future = X_future.reset_index(drop=True)

# Add a constant column for consistency with the existing forecast code.
X_train = sm.add_constant(X_train, has_constant="add")
X_future = sm.add_constant(X_future, has_constant="add")

# Ensure future features match the historical training columns.
X_future = X_future.reindex(
    columns=X_train.columns,
    fill_value=0
)

# --------------------------------------------------
# TRAIN THE RIDGE FORECAST MODEL
# --------------------------------------------------

# Use the same Ridge settings as the validation model.
from sklearn.linear_model import Ridge

sales_model = Ridge(alpha=100.0)

# Ridge does not need the constant column as an input.
sales_model.fit(
    X_train.drop(columns=["const"]),
    y_train
)


# --------------------------------------------------
# GENERATE BASELINE FORECAST
# --------------------------------------------------

# Predict sales for every store and date in the 2026 calendar
forecast_predictions = sales_model.predict(
    X_future.drop(columns=["const"])
)

# Prevent negative sales predictions
forecast_predictions = np.maximum(
    forecast_predictions,
    0
)

# Apply the 3% price increase once, beginning April 1, 2026
price_increase_date = pd.Timestamp("2026-04-01")

price_adjustment = np.where(
    forecast_calendar["date"] >= price_increase_date,
    1.03,
    1.00
)

forecast_calendar["forecast_total_sales"] = (
    forecast_predictions * price_adjustment
)

# Closed stores must have zero forecast sales
forecast_calendar.loc[
    forecast_calendar["open"] == 0,
    "forecast_total_sales"
] = 0

# --------------------------------------------------
# MODEL ACCURACY
# --------------------------------------------------

st.subheader("Forecast Model Performance")

# Show the model's R-squared value
# Calculate the model's R-squared on its historical training data.
r_squared = sales_model.score(
    X_train.drop(columns=["const"]),
    y_train
)

st.metric(
    "Model R-squared",
    f"{r_squared:.3f}"
)

st.caption(
    "R-squared measures how much of the variation in historical "
    "sales is explained by the regression model. It does not "
    "guarantee the same accuracy for 2026."
)

# --------------------------------------------------
# WEATHER WHAT-IF CONTROL
# --------------------------------------------------

st.subheader("Weather What-If Analysis")

# Allow the user to test warmer or colder conditions
temperature_change = st.slider(
    "Adjust forecast temperature (°C)",
    min_value=-5,
    max_value=5,
    value=0,
    step=1
)

# Adjust only the temperature feature for the alternative scenario
X_weather = X_future.copy()

X_weather["temp_high_c"] = (
    X_weather["temp_high_c"] + temperature_change
)

# Predict sales under the adjusted temperature scenario
weather_predictions = sales_model.predict(
    X_weather.drop(columns=["const"])
)

weather_predictions = np.maximum(
    weather_predictions,
    0
)

# Apply the same price increase once to the alternative forecast
weather_predictions = (
    weather_predictions * price_adjustment
)

# Closed stores remain at zero
weather_predictions = np.where(
    forecast_calendar["open"] == 0,
    0,
    weather_predictions
)

# Calculate the total sales under the weather scenario
weather_total = weather_predictions.sum()

st.metric(
    "Total Sales Under Weather Scenario",
    f"${weather_total:,.2f}"
)

# --------------------------------------------------
# SAVE REQUIRED FORECAST FILE
# --------------------------------------------------

# Create the exact three-column output required by the assignment
forecast_output = forecast_calendar[
    ["date", "store_id", "forecast_total_sales"]
].copy()

# Format dates consistently
forecast_output["date"] = (
    forecast_output["date"].dt.strftime("%Y-%m-%d")
)

# Round forecast sales to two decimal places
forecast_output["forecast_total_sales"] = (
    forecast_output["forecast_total_sales"].round(2)
)

# Save the CSV in the main project folder
forecast_output.to_csv(
    "forecast_2026.csv",
    index=False
)

# --------------------------------------------------
# MONTHLY FORECAST CHART
# --------------------------------------------------

st.subheader("2026 Monthly Sales Forecast")

# Convert the date column back to datetime for grouping
forecast_chart_data = forecast_calendar.copy()

forecast_chart_data["month_name"] = (
    forecast_chart_data["date"].dt.strftime("%B")
)

# Calculate monthly sales across all stores
monthly_forecast = (
    forecast_chart_data.groupby("month_name")[
        "forecast_total_sales"
    ]
    .sum()
    .reset_index()
)

# Keep months in calendar order
month_order = [
    "January", "February", "March", "April",
    "May", "June", "July", "August",
    "September", "October", "November", "December"
]

monthly_forecast["month_name"] = pd.Categorical(
    monthly_forecast["month_name"],
    categories=month_order,
    ordered=True
)

monthly_forecast = monthly_forecast.sort_values(
    "month_name"
)

fig_forecast = px.bar(
    monthly_forecast,
    x="month_name",
    y="forecast_total_sales",
    labels={
        "month_name": "Month",
        "forecast_total_sales": "Forecast Sales ($)"
    },
    title="Forecasted Monthly Sales Across All Stores"
)

st.plotly_chart(
    fig_forecast,
    use_container_width=True
)


# --------------------------------------------------
# 2025 ACTUAL VS 2026 FORECAST
# --------------------------------------------------

st.header("2025 Actual vs 2026 Forecast")

st.write(
    "Compare historical sales from 2025 with the predicted "
    "sales for 2026."
)

# --------------------------------------------------
# PREPARE 2025 ACTUAL SALES
# --------------------------------------------------

# Select historical sales from 2025
actual_2025 = sales[
    (sales["date"].dt.year == 2025) &
    (sales["open"] == 1)
].copy()

# Group actual sales by month
actual_monthly = (
    actual_2025.groupby(
        actual_2025["date"].dt.month
    )["total_sales"]
    .sum()
    .reset_index()
)

actual_monthly.columns = [
    "month",
    "actual_sales"
]

# --------------------------------------------------
# PREPARE 2026 FORECAST SALES
# --------------------------------------------------

# Group forecast sales by month
forecast_monthly = (
    forecast_calendar.groupby(
        forecast_calendar["date"].dt.month
    )["forecast_total_sales"]
    .sum()
    .reset_index()
)

forecast_monthly.columns = [
    "month",
    "forecast_sales"
]


# --------------------------------------------------
# DISPLAY MONTHLY COMPARISON
# --------------------------------------------------

# --------------------------------------------------
# DISPLAY MONTHLY COMPARISON
# --------------------------------------------------

# Combine actual and forecast monthly sales.
monthly_comparison = actual_monthly.merge(
    forecast_monthly,
    on="month",
    how="outer"
).fillna(0)

# Convert month numbers into readable names.
monthly_comparison["Month"] = pd.to_datetime(
    monthly_comparison["month"],
    format="%m"
).dt.strftime("%B")

# Create a comparison chart.
monthly_chart = px.bar(
    monthly_comparison,
    x="Month",
    y=["actual_sales", "forecast_sales"],
    barmode="group",
    title="Monthly Sales: 2025 Actual vs 2026 Forecast",
    labels={
        "value": "Sales ($)",
        "variable": "Sales Type"
    }
)

# Replace the default column names with readable legend entries.
monthly_chart.for_each_trace(
    lambda trace: trace.update(
        name={
            "actual_sales": "2025 Actual",
            "forecast_sales": "2026 Forecast"
        }.get(trace.name, trace.name)
    )
)

# Display the chart.
st.plotly_chart(
    monthly_chart,
    use_container_width=True,
    key="monthly_sales_comparison"
)
# --------------------------------------------------
# WEEKLY SALES COMPARISON
# --------------------------------------------------

st.subheader("Weekly Sales Comparison")


# prep weekly sales comparison
# Find the Monday starting each week for 2025 actual sales
actual_2025["week_start"] = (
    actual_2025["date"]
    - pd.to_timedelta(actual_2025["date"].dt.weekday, unit="D")
)

# Include all 2025 dates, including the partial first and last weeks
actual_full_weeks = actual_2025.copy()

# Add the week number
actual_full_weeks["week_number"] = (
    actual_full_weeks["week_start"].dt.isocalendar().week
)

# Calculate total actual sales for each week
actual_weekly = (
    actual_full_weeks.groupby("week_number")["total_sales"]
    .sum()
    .reset_index()
)

actual_weekly.columns = ["week_number", "actual_sales"]


# Prepare 2026 forecast weeks
forecast_calendar["week_start"] = (
    forecast_calendar["date"]
    - pd.to_timedelta(forecast_calendar["date"].dt.weekday, unit="D")
)

forecast_calendar["week_end"] = (
    forecast_calendar["week_start"] + pd.Timedelta(days=6)
)

# Include all 2026 dates, including the partial first and last weeks
forecast_full_weeks = forecast_calendar.copy()

forecast_full_weeks["week_number"] = (
    forecast_full_weeks["week_start"].dt.isocalendar().week
)

# Calculate total forecast sales for each week
forecast_weekly = (
    forecast_full_weeks.groupby("week_number")["forecast_total_sales"]
    .sum()
    .reset_index()
)

forecast_weekly.columns = ["week_number", "forecast_sales"]


# Match actual and forecast sales by week number
weekly_comparison = actual_weekly.merge(
    forecast_weekly,
    on="week_number",
    how="inner"
)

# Sort weeks from lowest to highest
weekly_comparison = weekly_comparison.sort_values("week_number")

# Create the weekly comparison chart.
weekly_chart = px.line(
    weekly_comparison,
    x="week_number",
    y=["actual_sales", "forecast_sales"],
    markers=True,
    title="Weekly Sales: 2025 Actual vs 2026 Forecast",
    labels={
        "week_number": "Week of Year",
        "value": "Sales ($)",
        "variable": "Sales Type"
    }
)

# Replace the default column names with readable legend entries.
weekly_chart.for_each_trace(
    lambda trace: trace.update(
        name={
            "actual_sales": "2025 Actual",
            "forecast_sales": "2026 Forecast"
        }.get(trace.name, trace.name)
    )
)

# Keep the weeks in chronological order.
weekly_chart.update_xaxes(
    dtick=4,
    title="Week of Year"
)

# Improve the chart's appearance.
weekly_chart.update_layout(
    hovermode="x unified",
    legend_title="Sales Type"
)

# Display the chart.
st.plotly_chart(
    weekly_chart,
    use_container_width=True,
    key="weekly_sales_comparison"
)

# --------------------------------------------------
# COMBINE BOTH YEARS
# --------------------------------------------------

# Match the two datasets using their month numbers
year_comparison = actual_monthly.merge(
    forecast_monthly,
    on="month",
    how="outer"
)

# Convert month numbers into readable names
year_comparison["month_name"] = (
    pd.to_datetime(
        year_comparison["month"],
        format="%m"
    ).dt.month_name()
)

# Sort months chronologically
year_comparison = year_comparison.sort_values(
    "month"
)

# --------------------------------------------------
# DISPLAY COMPARISON CHART
# --------------------------------------------------

st.subheader("Monthly Sales Comparison")

# Reshape the data so both years can appear on one chart
comparison_chart = year_comparison.melt(
    id_vars="month_name",
    value_vars=["actual_sales", "forecast_sales"],
    var_name="Year",
    value_name="Sales"
)

# Give the chart clearer year labels
comparison_chart["Year"] = comparison_chart["Year"].replace({
    "actual_sales": "2025 Actual",
    "forecast_sales": "2026 Forecast"
})



fig_comparison = px.bar(
    comparison_chart,
    x="month_name",
    y="Sales",
    color="Year",
    barmode="group",
    category_orders={
        "month_name": [
            "January", "February", "March", "April",
            "May", "June", "July", "August",
            "September", "October", "November", "December"
        ]
    },
    labels={
    "month_name": "Month",
    "Sales": "Total Sales ($)",
    "Year": "Sales Period"
},
    
    title="2025 Actual Sales vs 2026 Forecast Sales"
)

# Clean up the legend title.
fig_comparison.update_layout(
    legend_title_text="Sales Period"
)

st.plotly_chart(
    fig_comparison,
    use_container_width=True
)

# --------------------------------------------------
# DISPLAY COMPARISON TABLE
# --------------------------------------------------

st.subheader("Monthly Sales Comparison Table")

# Calculate the difference between forecast and actual sales
year_comparison["sales_difference"] = (
    year_comparison["forecast_sales"] -
    year_comparison["actual_sales"]
)

# Display the comparison table
st.dataframe(
    year_comparison[
        [
            "month_name",
            "actual_sales",
            "forecast_sales",
            "sales_difference"
        ]
    ].rename(columns={
        "month_name": "Month",
        "actual_sales": "2025 Actual Sales",
        "forecast_sales": "2026 Forecast Sales",
        "sales_difference": "Difference"
    }).style.format({
        "2025 Actual Sales": "${:,.2f}",
        "2026 Forecast Sales": "${:,.2f}",
        "Difference": "${:,.2f}"
    }),
    use_container_width=True
)
# ---------------------------------------------------------
# WEEKLY FORECAST ACCURACY
# ---------------------------------------------------------

st.header("Weekly Forecast Accuracy")

# Use 2022–2024 to train the validation model.
# Use 2025 to test how accurately it predicts sales.
validation_training = training_data[
    training_data["year"] < 2025
].copy()

validation_actual = training_data[
    training_data["year"] == 2025
].copy()

# Combine the data and reset row numbers.
# This prevents the index mismatch that caused the KeyError.
validation_combined = pd.concat(
    [validation_training, validation_actual],
    ignore_index=True
)

# Identify the variables used by the model.
categorical_features = [
    "store_id",
    "month",
    "weekday",
    "holiday",
    "event",
    "brock_session",
    "promo"
]

numeric_features = [
    "year",
    "temp_high_c",
    "precip_mm"
]

# Fill missing values before creating model features.
for column in categorical_features:
    validation_combined[column] = (
        validation_combined[column].fillna("Unknown").astype(str)
    )

for column in numeric_features:
    validation_combined[column] = pd.to_numeric(
        validation_combined[column], errors="coerce"
    )

    validation_combined[column] = validation_combined[column].fillna(
        validation_combined[column].median()
    )

# Create a store-and-month interaction.
# This allows each store to have different seasonal sales patterns.
validation_combined["store_month"] = (
    validation_combined["store_id"].astype(str)
    + "_month_"
    + validation_combined["month"].astype(str)
)

# Include the new interaction in the categorical variables.
categorical_features.append("store_month")

# Convert categorical variables into numerical columns.
validation_features = pd.get_dummies(
    validation_combined[categorical_features + numeric_features],
    columns=categorical_features,
    drop_first=True,
    dtype=float
)

# Split the features by their row positions, not their old indexes.
split_position = len(validation_training)

validation_X_train = validation_features.iloc[:split_position].copy()
validation_X_test = validation_features.iloc[split_position:].copy()

# Separate the actual sales figures.
validation_y_train = validation_combined["total_sales"].iloc[
    :split_position
].reset_index(drop=True)

# Reset indexes so the model receives matching rows.
validation_X_train = validation_X_train.reset_index(drop=True)
validation_X_test = validation_X_test.reset_index(drop=True)

# Add the constant required by the regression model.
validation_X_train = sm.add_constant(validation_X_train)
validation_X_test = sm.add_constant(validation_X_test)

# Make sure the testing columns match the training columns.
validation_X_test = validation_X_test.reindex(
    columns=validation_X_train.columns,
    fill_value=0
)

# Use regularized regression to reduce extreme model coefficients.
from sklearn.linear_model import Ridge

validation_model = Ridge(alpha=100.0)

validation_model.fit(
    validation_X_train.drop(columns=["const"]),
    validation_y_train
)

# Generate predictions using the same feature columns.
validation_predictions = validation_model.predict(
    validation_X_test.drop(columns=["const"])
)

# Compare predicted sales with actual 2025 sales.
validation_results = validation_actual[
    ["date", "store_id", "total_sales"]
].copy().reset_index(drop=True)

validation_results["predicted_sales"] = validation_predictions




# Calculate the Monday date for each week.
validation_results["week_start"] = (
    validation_results["date"]
    - pd.to_timedelta(
        validation_results["date"].dt.weekday,
        unit="D"
    )
)

# ---------------------------------------------------------
# WEEKLY ACCURACY: INDIVIDUAL STORES
# ---------------------------------------------------------

# Calculate actual and predicted sales separately for each
# store and each Monday-to-Sunday week.
weekly_results = validation_results.groupby(
    ["store_id", "week_start"]
)[["total_sales", "predicted_sales"]].sum().reset_index()

# Remove store-weeks with no actual sales.
weekly_results = weekly_results[
    weekly_results["total_sales"] > 0
].copy()

# Calculate percentage error for each individual store-week.
weekly_results["percentage_error"] = (
    abs(
        weekly_results["total_sales"]
        - weekly_results["predicted_sales"]
    )
    / weekly_results["total_sales"]
) * 100

# Average the errors across all individual store-weeks.
mean_weekly_error = weekly_results["percentage_error"].mean()

st.metric(
    "Mean Store-Week Percentage Error",
    f"{mean_weekly_error:.2f}%"
)

st.write(
    "This calculation averages percentage errors across "
    "individual stores and weeks."
)
