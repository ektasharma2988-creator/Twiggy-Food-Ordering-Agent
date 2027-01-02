"""Indian place search and reverse geocoding using Photon (OpenStreetMap data)."""
import json
import math
import os
from functools import lru_cache
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PHOTON_URL = os.getenv("PHOTON_URL", "https://photon.komoot.io").rstrip("/")
INDIA_BBOX = "68.1,6.5,97.4,35.7"
# Used only for complete PIN codes; its policy does not allow autocomplete.
NOMINATIM_URL = os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org").rstrip("/")


def _pin_places(pin: str) -> tuple:
    params = {"postalcode": pin, "countrycodes": "in", "format": "jsonv2", "addressdetails": 1, "limit": 5}
    request = Request(f"{NOMINATIM_URL}/search?{urlencode(params)}",
                      headers={"User-Agent": "Twiggy-Food-Ordering/1.0"})
    with urlopen(request, timeout=8) as response:
        found = json.load(response)
    places = []
    for item in found:
        address = item.get("address", {})
        city = next((address[k] for k in ("city", "town", "village", "county", "state_district") if address.get(k)), "")
        locality = address.get("suburb") or address.get("neighbourhood") or city
        state = address.get("state", "")
        parts = [p for p in dict.fromkeys((pin, locality, city, state)) if p]
        places.append({
            "label": ", ".join(parts), "locality": locality, "city": city, "state": state,
            "postal_code": pin, "latitude": float(item["lat"]), "longitude": float(item["lon"]),
        })
    return tuple(places)


def haversine_km(lat1, lng1, lat2, lng2) -> float:
    """Straight-line distance between two points."""
    lat1, lng1, lat2, lng2 = map(math.radians, (lat1, lng1, lat2, lng2))
    a = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2)
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def _request(path: str, params: dict) -> list:
    request = Request(
        f"{PHOTON_URL}{path}?{urlencode(params)}",
        headers={"User-Agent": "Twiggy-Food-Ordering/1.0"},
    )
    with urlopen(request, timeout=8) as response:
        return json.load(response).get("features", [])


def _place(feature: dict) -> dict | None:
    properties = feature.get("properties", {})
    if properties.get("countrycode") != "IN":
        return None
    longitude, latitude = feature["geometry"]["coordinates"][:2]
    name = properties.get("name") or properties.get("street") or ""
    city = properties.get("city") or (
        name if properties.get("type") == "city" else properties.get("county", "")
    )
    locality = properties.get("district") or properties.get("locality") or name
    state = properties.get("state", "")
    parts = []
    for part in (name, locality, city, state):
        if part and part not in parts:
            parts.append(part)
    return {
        "label": ", ".join(parts),
        "locality": locality,
        "city": city,
        "state": state,
        "postal_code": properties.get("postcode", ""),
        "latitude": latitude,
        "longitude": longitude,
    }


@lru_cache(maxsize=500)
def search_places(query: str) -> tuple:
    if len(query.strip()) == 6 and query.strip().isdigit():
        return _pin_places(query.strip())
    features = _request("/api/", {"q": query, "limit": 15, "lang": "en", "bbox": INDIA_BBOX})
    places, seen = [], set()
    for feature in features:
        place = _place(feature)
        if place and place["label"] not in seen:
            seen.add(place["label"])
            places.append(place)
    return tuple(places[:7])


@lru_cache(maxsize=500)
def reverse_place(latitude: float, longitude: float) -> dict | None:
    for feature in _request("/reverse", {"lat": latitude, "lon": longitude, "lang": "en"}):
        place = _place(feature)
        if place:
            # Keep the device position, not the position of the nearest named feature.
            return {**place, "latitude": latitude, "longitude": longitude}
    return None
