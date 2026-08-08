import requests

USER_AGENT = {
    "User-Agent": "weather-meal-agent-demo"
}

def search_locations(query: str):

    if len(query.strip()) < 3:
        return []

    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={
            "q": query.strip(),
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": 20,
        },
        headers=USER_AGENT,
        timeout=20,
    )

    response.raise_for_status()

    results = response.json()

    suggestions = []

    for item in results:

        suggestions.append({
            "label": item.get(
                "display_name",
                ""
            ),
            "lat": item.get("lat"),
            "lon": item.get("lon"),
        })

    return suggestions
