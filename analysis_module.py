"""
OPTION 3 - Weather Analysis & Novelty Features
----------------------------------------------
Temperature trend detection, city comparison, AQI analysis,
heat-risk alerts and environmental health insights.
"""

from dsa_module import PriorityQueue, calculate_statistics


# ---------------------------------------------------------------
# 1. TEMPERATURE TREND DETECTION (least-squares slope)
# ---------------------------------------------------------------
def detect_trend(records, key="max"):
    """
    Returns {"slope", "label"}.
    slope = average change in temperature per day (°C/day).
    """
    values = [r[key] for r in records if r[key] is not None]
    n = len(values)

    if n < 2:
        return {"slope": 0.0, "label": "Not enough data"}

    x_mean = (n - 1) / 2
    y_mean = sum(values) / n

    top = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
    bottom = sum((i - x_mean) ** 2 for i in range(n))
    slope = top / bottom

    if slope > 0.3:
        label = "Rising (getting warmer)"
    elif slope < -0.3:
        label = "Falling (getting colder)"
    else:
        label = "Stable"

    return {"slope": round(slope, 2), "label": label}


# ---------------------------------------------------------------
# 2. CITY COMPARISON
# ---------------------------------------------------------------
def city_summary(records):
    """Weekly averages of one city."""
    def avg(key):
        stats = calculate_statistics([r[key] for r in records])
        return stats["mean"] if stats else None

    rain_values = [r["rain"] for r in records if r["rain"] is not None]

    return {
        "Average max temperature (°C)": avg("max"),
        "Average min temperature (°C)": avg("min"),
        "Average humidity (%)": avg("humidity"),
        "Average wind speed (km/h)": avg("wind"),
        "Total rainfall (mm)": round(sum(rain_values), 1)
    }


def compare_cities(records_a, records_b, name_a, name_b):
    """Returns (summary_a, summary_b, list of comparison sentences)."""
    a = city_summary(records_a)
    b = city_summary(records_b)

    sentences = []

    def compare(label, key, higher_word, lower_word, unit):
        va, vb = a[key], b[key]

        if va is None or vb is None:
            return

        if va == vb:
            sentences.append(label + " is the same in both cities.")
        elif va > vb:
            sentences.append(name_a + " is " + higher_word + " than " + name_b +
                             " by " + str(round(va - vb, 1)) + " " + unit + ".")
        else:
            sentences.append(name_b + " is " + higher_word + " than " + name_a +
                             " by " + str(round(vb - va, 1)) + " " + unit + ".")

    compare("Temperature", "Average max temperature (°C)", "warmer", "colder", "°C")
    compare("Humidity", "Average humidity (%)", "more humid", "less humid", "%")
    compare("Wind", "Average wind speed (km/h)", "windier", "calmer", "km/h")
    compare("Rainfall", "Total rainfall (mm)", "rainier", "drier", "mm")

    return a, b, sentences


# ---------------------------------------------------------------
# 3. AQI ANALYSIS (US AQI scale)
# ---------------------------------------------------------------
def aqi_category(aqi):
    """Returns (category, advice)."""
    if aqi is None:
        return "Unknown", "Air quality data is not available."
    if aqi <= 50:
        return "Good", "Air quality is satisfactory. Enjoy outdoor activities."
    if aqi <= 100:
        return "Moderate", "Acceptable, but very sensitive people should limit long outdoor activity."
    if aqi <= 150:
        return "Unhealthy for Sensitive Groups", "Children, elderly and people with asthma should reduce outdoor exercise."
    if aqi <= 200:
        return "Unhealthy", "Everyone should reduce long outdoor activity. Wear a mask outside."
    if aqi <= 300:
        return "Very Unhealthy", "Avoid outdoor activity. Keep windows closed."
    return "Hazardous", "Health emergency. Stay indoors."


# ---------------------------------------------------------------
# 4. HEAT INDEX AND HEAT-RISK ALERTS
# ---------------------------------------------------------------
def heat_index(temp_c, humidity):
    """'Feels like' temperature in °C (Rothfusz formula, used when hot)."""
    if temp_c is None or humidity is None:
        return temp_c

    t = temp_c * 9 / 5 + 32      # Fahrenheit
    rh = humidity

    if t < 80:                   # heat index is only meaningful when hot
        return temp_c

    hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh
          - 0.22475541 * t * rh - 0.00683783 * t * t
          - 0.05481717 * rh * rh + 0.00122874 * t * t * rh
          + 0.00085282 * t * rh * rh - 0.00000199 * t * t * rh * rh)

    return round((hi - 32) * 5 / 9, 1)


def heat_risk_level(feels_like):
    """Returns (label, priority). Priority 1 = most severe."""
    if feels_like >= 51:
        return "Extreme Danger", 1
    if feels_like >= 39:
        return "Danger", 2
    if feels_like >= 32:
        return "Extreme Caution", 3
    if feels_like >= 27:
        return "Caution", 4
    return "No heat risk", 5


def generate_alerts(records):
    """
    Checks every day for heat, cold, wind and rain risks.
    A Priority Queue returns the most severe alerts first.
    """
    queue = PriorityQueue()

    for r in records:
        date = r["date"]

        if r["max"] is not None:
            feels = heat_index(r["max"], r["humidity"])
            label, priority = heat_risk_level(feels)

            if priority < 5:
                queue.push(priority, {
                    "date": date,
                    "type": "Heat",
                    "priority": priority,
                    "message": label + ": feels like " + str(feels) + " °C"
                })

        if r["min"] is not None and r["min"] <= 0:
            queue.push(3, {
                "date": date,
                "type": "Cold",
                "priority": 3,
                "message": "Freezing temperature (" + str(r["min"]) + " °C)"
            })

        if r["wind"] is not None and r["wind"] >= 40:
            priority = 2 if r["wind"] >= 60 else 3
            queue.push(priority, {
                "date": date,
                "type": "Wind",
                "priority": priority,
                "message": "Strong wind (" + str(r["wind"]) + " km/h)"
            })

        if r["rain"] is not None and r["rain"] >= 20:
            priority = 2 if r["rain"] >= 50 else 3
            queue.push(priority, {
                "date": date,
                "type": "Rain",
                "priority": priority,
                "message": "Heavy rainfall (" + str(r["rain"]) + " mm)"
            })

    alerts = []

    while not queue.is_empty():
        alerts.append(queue.pop())

    return alerts


# ---------------------------------------------------------------
# 5. ENVIRONMENTAL HEALTH INSIGHTS
# ---------------------------------------------------------------
def health_insights(records, air_quality=None):
    """Returns a list of simple health tips for the week."""
    tips = []

    if air_quality:
        category, advice = aqi_category(air_quality["aqi"])
        tips.append("Air quality is " + category + " (AQI " +
                    str(air_quality["aqi"]) + "). " + advice)

    humidity = calculate_statistics([r["humidity"] for r in records])

    if humidity:
        if humidity["mean"] >= 70:
            tips.append("High humidity this week: sweat evaporates slowly, so drink more water and avoid heavy work in the afternoon.")
        elif humidity["mean"] <= 30:
            tips.append("Dry air this week: use moisturiser, drink water regularly and protect your eyes and throat.")

    highest_feels = max(
        (heat_index(r["max"], r["humidity"]) for r in records if r["max"] is not None),
        default=None
    )

    if highest_feels is not None:
        if highest_feels >= 32:
            tips.append("Hot days ahead: stay in shade, wear light clothes and avoid sun from 12 to 4 pm.")
        elif highest_feels <= 10:
            tips.append("Cold days ahead: wear warm layers, especially children and elderly people.")

    if any(r["min"] is not None and r["min"] <= 0 for r in records):
        tips.append("Freezing nights expected: protect yourself from cold and ice.")

    total_rain = sum(r["rain"] for r in records if r["rain"] is not None)

    if total_rain >= 30:
        tips.append("Lots of rain expected (" + str(round(total_rain, 1)) + " mm): carry an umbrella and be careful on wet roads.")
    elif total_rain == 0:
        tips.append("No rain expected this week.")

    if not tips:
        tips.append("Weather conditions look normal this week.")

    return tips


if __name__ == "__main__":
    sample = [
        {"date": "2026-12-20", "max": 35.0, "min": 24.0, "humidity": 60.0, "wind": 12.0, "rain": 0.0},
        {"date": "2026-12-21", "max": 37.5, "min": 25.0, "humidity": 65.0, "wind": 45.0, "rain": 25.0},
    ]

    print(detect_trend(sample))
    print(generate_alerts(sample))
    print(health_insights(sample, {"aqi": 120, "pm10": 80, "pm2_5": 45}))
