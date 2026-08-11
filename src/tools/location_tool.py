try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

import requests


USER_AGENT = {
    "User-Agent": "weather-meal-agent-demo"
}


def _safe_text(value):
    if value is None:
        return ""
    return str(value).strip()


def _pick_city(address):
    for key in [
        "city",
        "town",
        "village",
        "municipality",
        "county",
        "suburb",
        "hamlet",
    ]:
        value = address.get(key)
        if value:
            return value
    return ""


def _pick_region(address):
    for key in [
        "state",
        "region",
        "province",
        "state_district",
        "county",
    ]:
        value = address.get(key)
        if value:
            return value
    return ""


def _build_location(item):
    address = item.get("address", {})

    country = address.get("country", "")
    region = _pick_region(address)
    city = _pick_city(address)

    return {
        "country": country,
        "region": region,
        "city": city,
        "latitude": float(item["lat"]),
        "longitude": float(item["lon"]),
        "display_name": item.get("display_name", ""),
    }


def geocode_text_location(
    country: str = "",
    region: str = "",
    city: str = "",
    pincode: str = "",
):
    country = _safe_text(country)
    region = _safe_text(region)
    city = _safe_text(city)
    pincode = _safe_text(pincode)

    query_parts = []

    if city:
        query_parts.append(city)

    if region:
        query_parts.append(region)

    if pincode:
        query_parts.append(pincode)

    if country:
        query_parts.append(country)

    query = ", ".join(query_parts)

    if not query:
        raise ValueError(
            "Please enter a city, pincode, state, or country."
        )

    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={
            "q": query,
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": 10,
        },
        headers=USER_AGENT,
        timeout=20,
    )

    response.raise_for_status()

    results = response.json()

    if not results:
        raise ValueError(
            f"Location not found: {query}"
        )

    selected = results[0]

    location = _build_location(selected)

    if not location["country"]:
        location["country"] = country

    if not location["region"]:
        location["region"] = region

    if not location["city"]:
        location["city"] = city

    return location


def reverse_geocode_location(
    latitude,
    longitude,
):
    response = requests.get(
        "https://nominatim.openstreetmap.org/reverse",
        params={
            "lat": latitude,
            "lon": longitude,
            "format": "jsonv2",
            "addressdetails": 1,
        },
        headers=USER_AGENT,
        timeout=20,
    )

    response.raise_for_status()

    item = response.json()

    return _build_location(item)


def get_location(
    location_source=None,
    country="",
    region="",
    city="",
    pincode="",
    latitude=None,
    longitude=None,
):
    if latitude is not None and longitude is not None:
        return reverse_geocode_location(
            latitude,
            longitude,
        )

    return geocode_text_location(
        country=country,
        region=region,
        city=city,
        pincode=pincode,
    )
