"""
OPTION 1 - Weather Data Collection & API Integration
----------------------------------------------------
Fetches city coordinates, 7-day forecast (max/min temperature, humidity,
wind speed, rainfall) and air quality using the free Open-Meteo APIs.
"""

import time

import requests

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TIMEOUT = 10
RETRIES = 3


class WeatherError(Exception):
    """Raised when weather data cannot be collected."""


def _get_json(url, params):
    """Send a GET request (with retries) and return the JSON dictionary."""
    host = url.split("/")[2]
    last_problem = "no response"

    for attempt in range(RETRIES):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=TIMEOUT,
                headers={"User-Agent": "WeatherWise/1.0"}
            )

            # Server busy or temporary problem: wait and try again
            if response.status_code in (429, 500, 502, 503, 504):
                last_problem = "server busy, status " + str(response.status_code)
                time.sleep(1.5 * (attempt + 1))
                continue

            if response.status_code >= 400:
                reason = ""

                try:
                    reason = str(response.json().get("reason", ""))
                except ValueError:
                    pass

                raise WeatherError(
                    "API error from " + host + " (status " +
                    str(response.status_code) + "). " + reason
                )

            data = response.json()

        except requests.exceptions.Timeout:
            last_problem = "request timed out"
            time.sleep(1.5 * (attempt + 1))
            continue

        except requests.exceptions.RequestException as error:
            raise WeatherError(
                "Could not connect to " + host + ": " + str(error)[:150]
            ) from error

        except ValueError as error:
            raise WeatherError("Invalid data received from " + host + ".") from error

        if not isinstance(data, dict):
            raise WeatherError("Invalid data received from " + host + ".")

        return data

    raise WeatherError(
        "Weather service is busy or not responding (" + last_problem +
        "). Please try again in a minute."
    )


def get_coordinates(city):
    """City name -> dictionary with name, country, latitude, longitude."""
    city = city.strip()

    if not city:
        raise WeatherError("City name cannot be empty.")

    data = _get_json(GEO_URL, {
        "name": city,
        "count": 1,
        "language": "en",
        "format": "json"
    })

    results = data.get("results")

    if not results:
        raise WeatherError("City '" + city + "' not found.")

    first = results[0]

    return {
        "name": first.get("name", city),
        "country": first.get("country", ""),
        "latitude": first["latitude"],
        "longitude": first["longitude"]
    }


def get_forecast(latitude, longitude, days=7):
    """
    Returns a list of dictionaries, one for each day:
    {"date", "max", "min", "humidity", "wind", "rain"}
    """
    data = _get_json(FORECAST_URL, {
        "latitude": latitude,
        "longitude": longitude,
        "daily": "temperature_2m_max,temperature_2m_min,"
                 "wind_speed_10m_max,precipitation_sum",
        "hourly": "relative_humidity_2m",
        "forecast_days": days,
        "timezone": "auto"
    })

    daily = data.get("daily")
    hourly = data.get("hourly")

    if not daily or not hourly:
        raise WeatherError("Required weather information is missing.")

    required = [
        "time",
        "temperature_2m_max",
        "temperature_2m_min",
        "wind_speed_10m_max",
        "precipitation_sum"
    ]

    for key in required:
        if key not in daily:
            raise WeatherError("Missing weather information: " + key)

    if "time" not in hourly or "relative_humidity_2m" not in hourly:
        raise WeatherError("Humidity information is missing.")

    number_of_days = len(daily["time"])

    if number_of_days == 0:
        raise WeatherError("No forecast data available.")

    for key in required[1:]:
        if len(daily[key]) != number_of_days:
            raise WeatherError("Incomplete daily weather data.")

    # Dictionary: date -> list of hourly humidity values
    humidity_by_date = {}

    for time_text, value in zip(hourly["time"], hourly["relative_humidity_2m"]):
        date = time_text.split("T")[0]

        if value is not None:
            humidity_by_date.setdefault(date, []).append(value)

    records = []

    for i in range(number_of_days):
        date = daily["time"][i]
        values = humidity_by_date.get(date, [])

        records.append({
            "date": date,
            "max": daily["temperature_2m_max"][i],
            "min": daily["temperature_2m_min"][i],
            "humidity": round(sum(values) / len(values), 1) if values else None,
            "wind": daily["wind_speed_10m_max"][i],
            "rain": daily["precipitation_sum"][i]
        })

    return records


def get_air_quality(latitude, longitude):
    """
    Current air quality. Returns {"aqi", "pm10", "pm2_5"}
    or None if air quality data is not available.
    """
    try:
        data = _get_json(AIR_URL, {
            "latitude": latitude,
            "longitude": longitude,
            "current": "us_aqi,pm10,pm2_5",
            "timezone": "auto"
        })
    except WeatherError:
        return None

    current = data.get("current")

    if not current or current.get("us_aqi") is None:
        return None

    return {
        "aqi": current.get("us_aqi"),
        "pm10": current.get("pm10"),
        "pm2_5": current.get("pm2_5")
    }


def get_weather_for_city(city):
    """Main function: city name -> (location, records)."""
    location = get_coordinates(city)
    records = get_forecast(location["latitude"], location["longitude"])
    return location, records


if __name__ == "__main__":
    name = input("Enter your city name: ")

    try:
        place, data = get_weather_for_city(name)
    except WeatherError as error:
        print("Error:", error)
    else:
        print("\nCity:", place["name"], place["country"])

        for day in data:
            print(day["date"], "| Max:", day["max"], "| Min:", day["min"],
                  "| Humidity:", day["humidity"], "| Wind:", day["wind"],
                  "| Rain:", day["rain"])
