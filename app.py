"""
OPTION 4 - Dashboard & Visualization (Streamlit)
------------------------------------------------
Integrates all modules:
    api_module.py       -> Option 1 (data collection)
    dsa_module.py       -> Option 2 (DSA)
    analysis_module.py  -> Option 3 (analysis and novelty features)

Run with:   streamlit run app.py
"""

import pandas as pd
import streamlit as st

from api_module import WeatherError, get_weather_for_city, get_air_quality
from dsa_module import (
    Stack, Queue, bubble_sort, linear_search_by_date, binary_search_by_date,
    hottest_day, coldest_day, temperature_statistics
)
from analysis_module import (
    detect_trend, compare_cities, aqi_category, generate_alerts,
    health_insights, heat_index
)

st.set_page_config(page_title="WeatherWise", page_icon="🌦️", layout="wide")

COLUMN_NAMES = {
    "date": "Date",
    "max": "Max Temp (°C)",
    "min": "Min Temp (°C)",
    "humidity": "Humidity (%)",
    "wind": "Wind (km/h)",
    "rain": "Rainfall (mm)"
}


# ---------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------
@st.cache_data(ttl=600, show_spinner="Fetching weather data...")
def load_city(city):
    """Fetch forecast and air quality for one city (cached for 10 minutes)."""
    location, records = get_weather_for_city(city)
    air = get_air_quality(location["latitude"], location["longitude"])
    return location, records, air


def to_dataframe(records):
    df = pd.DataFrame(records)
    return df.rename(columns=COLUMN_NAMES)


def build_report(location, records, stats, trend, air, alerts, tips):
    """Plain-text weather report for download."""
    lines = []
    lines.append("WEATHERWISE REPORT")
    lines.append("City: " + location["name"] + ", " + location["country"])
    lines.append("")
    lines.append("7-DAY FORECAST")

    for r in records:
        lines.append(
            r["date"] + " | Max " + str(r["max"]) + " C | Min " + str(r["min"]) +
            " C | Humidity " + str(r["humidity"]) + " % | Wind " + str(r["wind"]) +
            " km/h | Rain " + str(r["rain"]) + " mm"
        )

    hot = hottest_day(records)
    cold = coldest_day(records)
    lines.append("")
    lines.append("Hottest day: " + hot["date"] + " (" + str(hot["max"]) + " C)")
    lines.append("Coldest day: " + cold["date"] + " (" + str(cold["min"]) + " C)")
    lines.append("Average max temperature: " + str(stats["Maximum temperature"]["mean"]) + " C")
    lines.append("Temperature trend: " + trend["label"] + " (" + str(trend["slope"]) + " C/day)")

    if air:
        category, _ = aqi_category(air["aqi"])
        lines.append("Air quality: AQI " + str(air["aqi"]) + " (" + category + ")")

    lines.append("")
    lines.append("ALERTS")

    if alerts:
        for a in alerts:
            lines.append(a["date"] + " - " + a["type"] + ": " + a["message"])
    else:
        lines.append("No alerts.")

    lines.append("")
    lines.append("HEALTH INSIGHTS")

    for tip in tips:
        lines.append("- " + tip)

    return "\n".join(lines)


# ---------------------------------------------------------------
# Session state (Stack = search history)
# ---------------------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = Stack()

if "active_city" not in st.session_state:
    st.session_state.active_city = ""

if "compare_city" not in st.session_state:
    st.session_state.compare_city = ""


# ---------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------
st.sidebar.title("🌦️ WeatherWise")
city_input = st.sidebar.text_input("City name", placeholder="e.g. London")
compare_input = st.sidebar.text_input("Compare with (optional)", placeholder="e.g. Paris")

if st.sidebar.button("Get Weather", type="primary"):
    if not city_input.strip():
        st.sidebar.error("Please enter a city name.")
    else:
        st.session_state.active_city = city_input.strip()
        st.session_state.compare_city = compare_input.strip()
        st.session_state.history.push(city_input.strip())

st.sidebar.markdown("**Recent searches (Stack)**")
recent = st.session_state.history.items()[:5]

if recent:
    for item in recent:
        st.sidebar.write("• " + item)
else:
    st.sidebar.caption("No searches yet.")


# ---------------------------------------------------------------
# Main page
# ---------------------------------------------------------------
st.title("WeatherWise – Weather Data Analysis Dashboard")

if not st.session_state.active_city:
    st.info("Enter a city name in the sidebar and press **Get Weather**.")
    st.stop()

try:
    location, records, air = load_city(st.session_state.active_city)
except WeatherError as error:
    st.error(str(error))
    st.stop()

st.subheader("📍 " + location["name"] + ", " + location["country"])

# Calculations from the DSA and analysis modules
stats = temperature_statistics(records)
trend = detect_trend(records)
alerts = generate_alerts(records)
tips = health_insights(records, air)
hot = hottest_day(records)
cold = coldest_day(records)
total_rain = round(sum(r["rain"] for r in records if r["rain"] is not None), 1)

# Top summary cards
c1, c2, c3, c4 = st.columns(4)
c1.metric("Hottest day", str(hot["max"]) + " °C", hot["date"], delta_color="off")
c2.metric("Coldest day", str(cold["min"]) + " °C", cold["date"], delta_color="off")
c3.metric("Average max temp", str(stats["Maximum temperature"]["mean"]) + " °C")
c4.metric("Total rainfall", str(total_rain) + " mm")

# Alerts banner (most severe first)
for alert in alerts[:3]:
    text = alert["date"] + " – " + alert["type"] + ": " + alert["message"]

    if alert["priority"] <= 2:
        st.error("🚨 " + text)
    else:
        st.warning("⚠️ " + text)

tab_forecast, tab_graphs, tab_dsa, tab_analysis, tab_compare, tab_report = st.tabs(
    ["📅 Forecast", "📊 Graphs", "🧮 DSA Tools", "🔍 Analysis", "🆚 Compare", "📝 Report"]
)

df = to_dataframe(records)

# ----- Forecast tab -----
with tab_forecast:
    st.subheader("7-Day Forecast")
    st.dataframe(df, hide_index=True)

# ----- Graphs tab -----
with tab_graphs:
    chart_df = df.set_index("Date")

    st.subheader("Temperature")
    st.line_chart(chart_df[["Max Temp (°C)", "Min Temp (°C)"]])

    left, right = st.columns(2)

    with left:
        st.subheader("Humidity (%)")
        st.bar_chart(chart_df[["Humidity (%)"]])

    with right:
        st.subheader("Wind speed (km/h)")
        st.bar_chart(chart_df[["Wind (km/h)"]])

    st.subheader("Rainfall (mm)")
    st.bar_chart(chart_df[["Rainfall (mm)"]])

# ----- DSA tab -----
with tab_dsa:
    st.subheader("Sorting (Bubble Sort)")

    sort_options = {
        "Max temperature": "max",
        "Min temperature": "min",
        "Humidity": "humidity",
        "Wind speed": "wind",
        "Rainfall": "rain"
    }

    s1, s2 = st.columns(2)
    sort_label = s1.selectbox("Sort by", list(sort_options.keys()))
    order = s2.radio("Order", ["High to low", "Low to high"], horizontal=True)

    sorted_records = bubble_sort(
        records, sort_options[sort_label], descending=(order == "High to low")
    )
    st.dataframe(to_dataframe(sorted_records), hide_index=True)

    st.subheader("Date search")

    d1, d2 = st.columns(2)
    chosen_date = d1.selectbox("Date", [r["date"] for r in records])
    method = d2.radio("Method", ["Linear search", "Binary search"], horizontal=True)

    if method == "Linear search":
        found = linear_search_by_date(records, chosen_date)
    else:
        found = binary_search_by_date(records, chosen_date)

    if found:
        st.success("Record found using " + method.lower())
        st.dataframe(to_dataframe([found]), hide_index=True)
    else:
        st.error("Date not found in forecast.")

    st.subheader("Temperature statistics")
    stats_df = pd.DataFrame(stats).T
    st.dataframe(stats_df)

    st.subheader("Stack and Queue")

    q1, q2 = st.columns(2)

    with q1:
        last_search = st.session_state.history.peek()
        st.write("**Stack (last searched city):** " + str(last_search))
        st.caption("Last In, First Out")

    with q2:
        day_queue = Queue()

        for r in records:
            day_queue.enqueue(r["date"])

        today = day_queue.dequeue()
        st.write("**Queue (today dequeued):** " + str(today))
        st.write("Next in queue: " + str(day_queue.front()) +
                 " | Days waiting: " + str(day_queue.size()))
        st.caption("First In, First Out")

# ----- Analysis tab -----
with tab_analysis:
    st.subheader("Temperature trend")
    st.write("**" + trend["label"] + "** (" + str(trend["slope"]) + " °C per day)")

    st.subheader("Air quality (AQI)")

    if air:
        category, advice = aqi_category(air["aqi"])
        a1, a2, a3 = st.columns(3)
        a1.metric("US AQI", air["aqi"])
        a2.metric("PM2.5", air["pm2_5"])
        a3.metric("PM10", air["pm10"])
        st.info(category + ": " + advice)
    else:
        st.caption("Air quality data is not available for this city.")

    st.subheader("Heat-risk alerts (most severe first)")

    if alerts:
        st.dataframe(pd.DataFrame(alerts)[["date", "type", "message", "priority"]],
                     hide_index=True)
    else:
        st.success("No weather alerts for the next 7 days.")

    st.subheader("Feels-like temperature (heat index)")
    feels_df = pd.DataFrame({
        "Date": [r["date"] for r in records],
        "Max Temp (°C)": [r["max"] for r in records],
        "Feels like (°C)": [heat_index(r["max"], r["humidity"]) for r in records]
    }).set_index("Date")
    st.line_chart(feels_df)

    st.subheader("Environmental health insights")

    for tip in tips:
        st.write("• " + tip)

# ----- Compare tab -----
with tab_compare:
    if not st.session_state.compare_city:
        st.info("Type a second city in the sidebar (Compare with) and press Get Weather.")
    else:
        try:
            location_b, records_b, _ = load_city(st.session_state.compare_city)
        except WeatherError as error:
            st.error(str(error))
        else:
            summary_a, summary_b, sentences = compare_cities(
                records, records_b, location["name"], location_b["name"]
            )

            st.subheader(location["name"] + " vs " + location_b["name"])

            compare_df = pd.DataFrame({
                location["name"]: summary_a,
                location_b["name"]: summary_b
            })
            st.dataframe(compare_df)

            for sentence in sentences:
                st.write("• " + sentence)

            trend_df = pd.DataFrame({
                location["name"]: [r["max"] for r in records],
                location_b["name"]: [r["max"] for r in records_b]
            }, index=[r["date"] for r in records])

            st.subheader("Maximum temperature comparison")
            st.line_chart(trend_df)

# ----- Report tab -----
with tab_report:
    report = build_report(location, records, stats, trend, air, alerts, tips)
    st.text(report)
    st.download_button(
        "⬇️ Download report (.txt)",
        data=report,
        file_name="weatherwise_report_" + location["name"] + ".txt"
    )
