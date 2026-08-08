WEATHER_CODES = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing Rime Fog",
    51: "Light Drizzle",
    53: "Moderate Drizzle",
    55: "Dense Drizzle",
    61: "Slight Rain",
    63: "Moderate Rain",
    65: "Heavy Rain",
    71: "Snow Fall",
    80: "Rain Showers",
    95: "Thunderstorm",
}

def weather_description(code):
    return WEATHER_CODES.get(
        code,
        f"Weather Code {code}"
    )
