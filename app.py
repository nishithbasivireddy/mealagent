import asyncio
from pathlib import Path

import streamlit as st
from streamlit_js_eval import get_geolocation

from src.agents.workflow import run_workflow
from src.tools.weather_ui import weather_description
from src.tools.location_tool import geocode_text_location


st.set_page_config(
    page_title="Weather-Based Regional Meal Recommendation Agent",
    layout="wide",
)

st.title("Weather-Based Regional Meal Recommendation Agent")

st.write(
    "Weather-aware, region-aware meal recommendations with diabetic-safe review."
)


if "result" not in st.session_state:
    st.session_state.result = None

if "validated_location" not in st.session_state:
    st.session_state.validated_location = None

if "country" not in st.session_state:
    st.session_state.country = "India"

if "region" not in st.session_state:
    st.session_state.region = ""

if "city" not in st.session_state:
    st.session_state.city = ""

if "pincode" not in st.session_state:
    st.session_state.pincode = ""

if "latitude" not in st.session_state:
    st.session_state.latitude = None

if "longitude" not in st.session_state:
    st.session_state.longitude = None


def apply_validated_location(location):
    st.session_state.validated_location = location
    st.session_state.country = location.get("country", "")
    st.session_state.region = location.get("region", "")
    st.session_state.city = location.get("city", "")
    st.session_state.latitude = location.get("latitude")
    st.session_state.longitude = location.get("longitude")


def validate_manual_location():
    try:
        location = geocode_text_location(
            country=st.session_state.country,
            region=st.session_state.region,
            city=st.session_state.city,
        )

        apply_validated_location(location)

    except Exception as ex:
        st.session_state.validated_location = None
        st.session_state.latitude = None
        st.session_state.longitude = None
        st.session_state.location_error = str(ex)


def validate_pincode_location():
    try:
        location = geocode_text_location(
            country=st.session_state.country,
            pincode=st.session_state.pincode,
        )

        apply_validated_location(location)

    except Exception as ex:
        st.session_state.validated_location = None
        st.session_state.latitude = None
        st.session_state.longitude = None
        st.session_state.location_error = str(ex)


st.subheader("Location Settings")

location_label = st.radio(
    "Choose location source",
    [
        "Auto detect using browser GPS",
        "Use pincode / postal code",
        "Enter location manually",
    ],
    horizontal=True,
)

location_source = "gps"

if "location_error" in st.session_state:
    st.session_state.location_error = ""

if location_label == "Auto detect using browser GPS":
    location_source = "gps"

    st.info(
        "Allow browser location access when the browser asks for permission."
    )

    geo_data = get_geolocation()

    if geo_data:
        coords = geo_data.get(
            "coords",
            geo_data,
        )

        latitude = coords.get("latitude")
        longitude = coords.get("longitude")

        if latitude and longitude:
            st.session_state.latitude = latitude
            st.session_state.longitude = longitude

            st.success(
                f"GPS detected: {latitude}, {longitude}"
            )
        else:
            st.warning(
                "GPS data was received, but latitude and longitude were not available."
            )
    else:
        st.warning(
            "GPS location is not available yet. You can use pincode or manual mode."
        )

elif location_label == "Use pincode / postal code":
    location_source = "pincode"

    col1, col2 = st.columns(2)

    with col1:
        st.text_input(
            "Country",
            key="country",
            placeholder="India",
        )

    with col2:
        st.text_input(
            "Pincode / Postal Code",
            key="pincode",
            placeholder="517501",
        )

    st.button(
        "Validate Location",
        on_click=validate_pincode_location,
    )

else:
    location_source = "manual"

    st.caption(
        "Enter city first. After validation, Country and State / Region will auto-update."
    )

    col1, col2, col3 = st.columns(3)

    with col3:
        st.text_input(
            "City / Area",
            key="city",
            placeholder="Thanjavur",
        )

    with col1:
        st.text_input(
            "Country",
            key="country",
            placeholder="India",
        )

    with col2:
        st.text_input(
            "State / Region",
            key="region",
            placeholder="Tamil Nadu",
        )

    st.button(
        "Validate Location",
        on_click=validate_manual_location,
    )


if st.session_state.get("location_error"):
    st.warning(
        st.session_state.location_error
    )

    st.info(
        "Try a nearby major city or correct the spelling."
    )


if st.session_state.validated_location:
    resolved = st.session_state.validated_location

    st.success(
        f"""
Resolved Location

Country: {resolved.get('country', '')}

State / Region: {resolved.get('region', '')}

City / Area: {resolved.get('city', '')}

Latitude: {resolved.get('latitude', '')}

Longitude: {resolved.get('longitude', '')}
"""
    )


if st.button(
    "Generate Document"
):
    try:
        if location_source in ["manual", "pincode"]:
            if not st.session_state.validated_location:
                st.warning(
                    "Please validate the location before generating the document."
                )
                st.stop()

        with st.spinner(
            "Generating recommendations..."
        ):
            st.session_state.result = asyncio.run(
                run_workflow(
                    location_source=location_source,
                    country=st.session_state.country,
                    region=st.session_state.region,
                    city=st.session_state.city,
                    pincode=st.session_state.pincode,
                    latitude=st.session_state.latitude,
                    longitude=st.session_state.longitude,
                )
            )

    except Exception as ex:
        st.error(
            str(ex)
        )
        st.stop()


if st.session_state.result:
    result = st.session_state.result

    weather = result["weather"]

    location = weather["location"]

    st.subheader(
        "Detected / Selected Location"
    )

    st.success(
        f"{location['city']}, "
        f"{location['region']}, "
        f"{location['country']}"
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Temperature",
            f"{weather['temperature']} C",
        )

    with col2:
        st.metric(
            "Humidity",
            f"{weather['humidity']}%",
        )

    with col3:
        st.metric(
            "Wind",
            f"{weather['wind_speed']} km/h",
        )

    with col4:
        st.metric(
            "Weather",
            weather_description(
                weather["weather_code"]
            ),
        )

    st.info(
        result["climate_insight"]
    )

    if weather["temperature"] >= 35:
        st.error("🔥 Hot Weather Advisory")

    elif weather["temperature"] >= 25:
        st.warning("☀️ Warm Weather Conditions")

    else:
        st.success("🌤️ Pleasant Weather Conditions")

    st.subheader(
        "🍽️ Noon Meal Suggestions"
    )

    st.write(
        result["noon_meals"]
    )

    st.subheader(
        "🌙 Night Meal Suggestions"
    )

    st.write(
        result["night_meals"]
    )

    st.subheader(
        "🩺 Diabetic Review"
    )

    st.write(
        result["diabetic_review"]
    )

    document_path = result[
        "document_path"
    ]

    if Path(
        document_path
    ).exists():
        with open(
            document_path,
            "rb"
        ) as file:
            st.download_button(
                label="Download Word Report",
                data=file,
                file_name=f"weather_meal_report_{location['city'].replace(' ','_')}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )





