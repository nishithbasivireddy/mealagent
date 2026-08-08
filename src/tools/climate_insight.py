def get_climate_insight(weather):

    temperature = weather["temperature"]
    humidity = weather["humidity"]
    wind_speed = weather["wind_speed"]
    weather_code = weather.get("weather_code", 0)

    insights = []

    if temperature >= 35:
        insights.append(
            "Very hot conditions detected. Hydrating foods, electrolyte-rich drinks and lighter regional meals are recommended."
        )
    elif temperature >= 30:
        insights.append(
            "Hot weather detected. Cooling, hydrating and easy-to-digest regional meals are recommended."
        )
    elif temperature >= 25:
        insights.append(
            "Warm weather detected. Light regional meals that support hydration and comfort are recommended."
        )
    elif temperature >= 18:
        insights.append(
            "Pleasant weather conditions detected. Balanced regional meals are suitable."
        )
    else:
        insights.append(
            "Cool weather detected. Warm and nourishing regional meals may improve comfort."
        )

    if humidity >= 85:
        insights.append(
            "Very high humidity is present. Hydrating foods and lighter meal choices may improve comfort."
        )
    elif humidity >= 70:
        insights.append(
            "High humidity is present. Fresh fruits, hydrating drinks and lighter meals may help maintain comfort."
        )

    if wind_speed <= 5:
        insights.append(
            "Low wind conditions may increase perceived warmth, so heavy fried foods are best minimized."
        )
    elif wind_speed >= 20:
        insights.append(
            "Windy conditions are present. Warm and balanced meals can help maintain comfort."
        )

    if weather_code in [51, 53, 55, 61, 63, 65, 80]:
        insights.append(
            "Rainy or drizzly conditions are present. Warm soups, steamed foods and digestion-friendly meals are recommended."
        )

    elif weather_code in [45, 48]:
        insights.append(
            "Foggy conditions are present. Warm beverages and freshly prepared meals are recommended."
        )

    elif weather_code == 95:
        insights.append(
            "Thunderstorm conditions are possible. Warm and easily digestible meals are recommended."
        )

    return " ".join(insights)
