# Gull & Grind Sales Dashboard

## What the App Does

The Gull & Grind Sales Dashboard is a Streamlit application that lets users explore historical sales data from five cafes and ice-cream stores across the Niagara region.

The dashboard uses historical data from 2022–2025 to examine sales trends, customer activity, weather patterns and business efficiency. It also produces daily sales forecasts for all five stores for 2026.

## How to Use Each Section

### Business Overview
Displays key business metrics, year-over-year sales comparisons and the locations of the five stores.

### Sales Trends
Allows users to examine daily, weekly and monthly sales patterns and compare performance across stores.

### Sales Patterns
Examines how sales vary by weekday, month, holidays, festivals and Brock University academic sessions.

### Weather Analysis
Explores relationships between weather conditions and sales, including temperature and precipitation.

### Business Efficiency
Examines sales per customer, customers per staff hour and the effect of promotional days.

### About the Data
Provides information about the historical dataset, missing values and how closed days are handled.

### Forecast
Displays 2025 actual sales compared with the 2026 forecast. Users can also examine forecast results and adjust the weather assumptions.

## Forecast Method and Model Fit

The 2026 forecast uses Ridge regression with historical sales data from 2022–2025.

The model considers store identity, month, weekday, year, holidays, events, Brock sessions, promotions, temperature and precipitation. Store-month interactions are included to account for differences in seasonal sales patterns between locations.

Typical weather conditions are estimated using historical temperature averages for the corresponding time of year.

A 3% menu price increase is applied once beginning April 1, 2026.

**Model fit (R-squared): 0.570**

The R-squared value indicates that the model explains approximately 57% of the variation in historical sales within the training data.

## Closed Days and Missing Values

Stores marked as closed in the 2026 calendar receive a forecast of zero sales.

Port Dalhousie operates seasonally, while Niagara Falls has a shorter historical record because it opened in May 2024.

Missing values are excluded from calculations that require the missing information. They are not automatically treated as zero, since a missing value does not necessarily mean that no sales occurred.

## AI-Use Statement

ChatGPT was used as a coding and learning assistant to help troubleshoot Python errors, explain programming concepts, develop dashboard components and assist with documentation. The project was reviewed and tested in GitHub Codespaces.