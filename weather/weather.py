"""
Sugarcane Weather Module

Uses Open-Meteo to obtain live weather information.

Features:
    - Live weather data
    - Weather description
    - Cache last successful result
    - Use cached result if internet is unavailable
    - Save weather information to system_status.json
"""

import json
import logging
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import config


# =========================================================
# LOGGING
# =========================================================

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# =========================================================
# WEATHER CODE DESCRIPTION
# =========================================================
WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",

    45: "Fog",
    48: "Fog",

    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",

    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",

    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Heavy rain showers",

    95: "Thunderstorm",
    96: "Thunderstorm",
    99: "Thunderstorm",
}

# =========================================================
# SAVE WEATHER CACHE
# =========================================================

def save_weather_cache(weather_data):
    """
    Save the latest successful weather result.
    """

    try:

        with open(
            config.WEATHER_CACHE_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                weather_data,
                file,
                indent=4
            )

    except Exception as error:

        logger.error(
            "Could not save weather cache: %s",
            error
        )


# =========================================================
# LOAD WEATHER CACHE
# =========================================================

def load_weather_cache():
    """
    Load the last successful weather result.

    Returns:
        dict or None
    """

    if not config.WEATHER_CACHE_FILE.exists():

        return None

    try:

        with open(
            config.WEATHER_CACHE_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except Exception as error:

        logger.error(
            "Could not load weather cache: %s",
            error
        )

        return None


# =========================================================
# SAVE TO SYSTEM STATUS
# =========================================================

def save_weather_to_system_status(weather_data):
    """
    Add weather information to system_status.json.

    Existing AI-agent and optimization data are preserved.
    """

    try:

        if config.SYSTEM_STATUS_FILE.exists():

            with open(
                config.SYSTEM_STATUS_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                system_data = json.load(file)

        else:

            system_data = {}

        system_data["weather"] = weather_data

        with open(
            config.SYSTEM_STATUS_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                system_data,
                file,
                indent=4
            )

        logger.info(
            "Weather data saved to system_status.json."
        )

    except json.JSONDecodeError:

        logger.error(
            "system_status.json contains invalid JSON."
        )

    except Exception as error:

        logger.error(
            "Could not save weather to system status: %s",
            error
        )


# =========================================================
# VALIDATE COORDINATES
# =========================================================

def validate_coordinates():

    latitude = config.WEATHER_LATITUDE
    longitude = config.WEATHER_LONGITUDE

    if latitude is None or longitude is None:

        raise ValueError(
            "Weather latitude/longitude are not configured "
            "in config.py."
        )

    latitude = float(latitude)
    longitude = float(longitude)

    if not -90 <= latitude <= 90:

        raise ValueError(
            "Latitude must be between -90 and 90."
        )

    if not -180 <= longitude <= 180:

        raise ValueError(
            "Longitude must be between -180 and 180."
        )

    return latitude, longitude


# =========================================================
# FETCH LIVE WEATHER
# =========================================================

def fetch_live_weather():

    latitude, longitude = validate_coordinates()

    current_variables = ",".join(
        [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "precipitation",
            "rain",
            "weather_code",
            "wind_speed_10m",
        ]
    )

    params = {

        "latitude": latitude,

        "longitude": longitude,

        "current": current_variables,

        "temperature_unit": "celsius",

        "wind_speed_unit": "kmh",

        "precipitation_unit": "mm",

        "timezone": "auto",
    }

    url = (
        config.WEATHER_BASE_URL
        + "?"
        + urlencode(params)
    )

    request = Request(
        url,
        headers={
            "User-Agent":
                "Sugarcane-Precision-Farming/1.0"
        }
    )

    with urlopen(
        request,
        timeout=config.WEATHER_TIMEOUT
    ) as response:

        raw_data = response.read()

    api_data = json.loads(
        raw_data.decode("utf-8")
    )

    current = api_data.get("current")

    if not current:

        raise ValueError(
            "Open-Meteo returned no current weather data."
        )

    weather_code = int(
        current.get("weather_code", -1)
    )

    weather_data = {

        "status": "LIVE",

        "temperature_c": current.get(
            "temperature_2m"
        ),

        "humidity_percent": current.get(
            "relative_humidity_2m"
        ),

        "feels_like_c": current.get(
            "apparent_temperature"
        ),

        "rain_mm": current.get(
            "rain"
        ),

        "precipitation_mm": current.get(
            "precipitation"
        ),

        "wind_speed_kmh": current.get(
            "wind_speed_10m"
        ),

        "weather": WEATHER_CODES.get(
            weather_code,
            "Unknown"
        ),

        "weather_code": weather_code,

        "data_source": "Open-Meteo",

        "timestamp": current.get(
            "time"
        ),

        "retrieved_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "latitude": latitude,

        "longitude": longitude,
    }

    return weather_data


# =========================================================
# GET WEATHER
# =========================================================

def get_weather():

    try:

        weather_data = fetch_live_weather()

        logger.info(
            "Live weather data received successfully."
        )

        save_weather_cache(
            weather_data
        )

        save_weather_to_system_status(
            weather_data
        )

        return weather_data

    except (
        HTTPError,
        URLError,
        TimeoutError,
        ValueError,
        OSError
    ) as error:

        logger.warning(
            "Live weather request failed: %s",
            error
        )

        cached_data = load_weather_cache()

        if cached_data:

            cached_data["status"] = "CACHED"

            cached_data["cache_message"] = (
                "Live weather unavailable. "
                "Showing last successful weather data."
            )

            save_weather_to_system_status(
                cached_data
            )

            logger.warning(
                "Using cached weather data."
            )

            return cached_data

        return {
            "status": "UNAVAILABLE",

            "message": (
                "Live weather unavailable and "
                "no cached weather data exists."
            ),

            "data_source": "Open-Meteo",

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
        }


# =========================================================
# DISPLAY WEATHER
# =========================================================

def print_weather(weather):

    print()
    print("=" * 50)
    print(" SUGARCANE WEATHER")
    print("=" * 50)

    print(
        f"Status              : "
        f"{weather.get('status', 'UNKNOWN')}"
    )

    if weather.get("temperature_c") is not None:

        print(
            f"Temperature         : "
            f"{weather['temperature_c']} °C"
        )

        print(
            f"Humidity            : "
            f"{weather['humidity_percent']}%"
        )

        print(
            f"Feels Like          : "
            f"{weather['feels_like_c']} °C"
        )

        print(
            f"Rain                : "
            f"{weather['rain_mm']} mm"
        )

        print(
            f"Precipitation       : "
            f"{weather['precipitation_mm']} mm"
        )

        print(
            f"Wind Speed          : "
            f"{weather['wind_speed_kmh']} km/h"
        )

        print(
            f"Weather             : "
            f"{weather['weather']}"
        )

        print(
            f"Weather Code        : "
            f"{weather['weather_code']}"
        )

        print(
            f"Data Source         : "
            f"{weather['data_source']}"
        )

        print(
            f"Timestamp           : "
            f"{weather['timestamp']}"
        )

    else:

        print(
            f"Message             : "
            f"{weather.get('message')}"
        )

    if weather.get("cache_message"):

        print(
            f"Notice              : "
            f"{weather['cache_message']}"
        )

    print("=" * 50)


# =========================================================
# MAIN
# =========================================================

def main():

    try:

        weather = get_weather()

        print_weather(weather)

    except Exception as error:

        logger.exception(
            "Unexpected weather module error."
        )

        print(
            f"\nWeather module error: {error}"
        )


if __name__ == "__main__":

    main()
