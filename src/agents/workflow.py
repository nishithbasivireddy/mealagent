from pathlib import Path

from agents import Agent, Runner

from src.services.llm_factory import get_model
from src.tools.weather_tool import get_weather
from src.tools.weather_ui import weather_description
from src.tools.climate_insight import get_climate_insight
from src.documents.word_generator import create_document


def read_prompt(path: str) -> str:
    return Path(path).read_text(
        encoding="utf-8"
    )


async def run_workflow(
    location_source: str = "gps",
    country: str = "",
    region: str = "",
    city: str = "",
    pincode: str = "",
    latitude=None,
    longitude=None,
):

    model = get_model()

    weather = get_weather(
        location_source=location_source,
        country=country,
        region=region,
        city=city,
        pincode=pincode,
        latitude=latitude,
        longitude=longitude,
    )

    climate_insight = get_climate_insight(
        weather
    )

    location = weather["location"]

    resolved_country = location["country"]
    resolved_region = location["region"]
    resolved_city = location["city"]

    temperature = weather["temperature"]
    humidity = weather["humidity"]
    wind_speed = weather["wind_speed"]
    weather_code = weather["weather_code"]
    weather_condition = weather_description(weather_code)

    context = f"""
Country: {resolved_country}

State or Region: {resolved_region}

City or Area: {resolved_city}

Temperature: {temperature} C

Humidity: {humidity}%

Wind Speed: {wind_speed} km/h

Weather Condition: {weather_condition}

Climate Insight:
{climate_insight}
"""

    noon_agent = Agent(
        name="Noon Meal Agent",
        model=model,
        instructions=read_prompt(
            "prompts/noon_meal_prompt.txt"
        ),
    )

    night_agent = Agent(
        name="Night Meal Agent",
        model=model,
        instructions=read_prompt(
            "prompts/night_meal_prompt.txt"
        ),
    )

    diabetic_agent = Agent(
        name="Diabetic Review Agent",
        model=model,
        instructions=read_prompt(
            "prompts/diabetic_review_prompt.txt"
        ),
    )

    noon_result = await Runner.run(
        noon_agent,
        context,
    )

    night_result = await Runner.run(
        night_agent,
        context,
    )

    combined_meals = f"""
Location Details

Country: {resolved_country}
State or Region: {resolved_region}
City or Area: {resolved_city}

Weather Details

Temperature: {temperature} C
Humidity: {humidity}%
Wind Speed: {wind_speed} km/h
Weather Condition: {weather_condition}

Climate Insight

{climate_insight}

NOON MEAL

{noon_result.final_output}

NIGHT MEAL

{night_result.final_output}
"""

    diabetic_review = await Runner.run(
        diabetic_agent,
        combined_meals,
    )

    document_path = create_document(
        noon_meals=noon_result.final_output,
        night_meals=night_result.final_output,
        diabetic_review=diabetic_review.final_output,
        weather=weather,
        climate_insight=climate_insight,
    )

    return {
        "weather": weather,
        "climate_insight": climate_insight,
        "noon_meals": noon_result.final_output,
        "night_meals": night_result.final_output,
        "diabetic_review": diabetic_review.final_output,
        "document_path": document_path,
    }





