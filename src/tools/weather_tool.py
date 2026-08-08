import os

import requests

from src.tools.location_tool import get_location


def get_weather(
    location_source: str = "gps",
    country: str = "",
    region: str = "",
    city: str = "",
    pincode: str = "",
    latitude=None,
    longitude=None,
):

    location = get_location(
        location_source=location_source,
        country=country,
        region=region,
        city=city,
        pincode=pincode,
        latitude=latitude,
        longitude=longitude,
    )

    base_url = os.getenv(
        "WEATHER_BASE_URL",
        "https://api.open-meteo.com/v1/forecast",
    )

    response = requests.get(
        base_url,
        params={
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
            "timezone": "auto",
        },
        timeout=30,
    )

    response.raise_for_status()

    data = response.json()

    current = data["current"]

    return {
        "location": location,
        "temperature": current.get("temperature_2m"),
        "humidity": current.get("relative_humidity_2m"),
        "wind_speed": current.get("wind_speed_10m"),
        "weather_code": current.get("weather_code"),
    }
