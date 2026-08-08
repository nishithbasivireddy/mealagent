# Weather-Based Regional Meal Recommendation Agent

An AI-powered application that provides:

- Weather-aware meal recommendations
- Region-specific cuisine suggestions
- Diabetic-safe meal review
- Word report generation

## Features

- GPS Location Detection
- Manual Location Search
- Pincode/Postcode Search
- OpenStreetMap Geocoding
- Open-Meteo Weather API
- Regional Meal Recommendation Agent
- Diabetic Review Agent
- DOCX Report Generation

## Architecture

User Input
-> Location Resolution (OpenStreetMap)
-> Weather Retrieval (Open-Meteo)
-> Climate Insight Engine
-> Regional Meal Recommendation Agent
-> Diabetic Review Agent
-> DOCX Generator

## Tech Stack

- Python
- Streamlit
- OpenAI Agents SDK
- OpenStreetMap Nominatim
- Open-Meteo
- python-docx

## Run Locally

pip install -r requirements.txt

streamlit run app.py