"""Which restaurants have a known position, and how far they deliver."""
from backend.app.core.geocoding import haversine_km

MAX_DELIVERY_KM = 10
MINUTES_PER_KM = 3


def is_demo(restaurant) -> bool:
    return "demo" in (restaurant.tags or [])


def is_located(restaurant) -> bool:
    """Verified imports and labelled demos. Sample city restaurants have no position."""
    return (
        restaurant.latitude is not None
        and restaurant.longitude is not None
        and (restaurant.is_sample is False or is_demo(restaurant))
    )


def delivery_radius(restaurant) -> float:
    return restaurant.delivery.radius_km if restaurant.delivery else MAX_DELIVERY_KM


def check_delivery(restaurant, address) -> dict:
    """Distance and estimated time from a located restaurant to an address pin."""
    result = {"restaurant": restaurant.name, "available": False, "distance_km": None, "eta_minutes": None}
    if address.latitude is None or address.longitude is None:
        return {**result, "detail": "Add a map pin to this address to check delivery."}
    distance = haversine_km(restaurant.latitude, restaurant.longitude, address.latitude, address.longitude)
    result["distance_km"] = round(distance, 2)
    limit = delivery_radius(restaurant)
    if distance > limit:
        return {**result, "detail": f"{restaurant.name} delivers up to {limit:g} km."}
    return {
        **result,
        "available": True,
        "eta_minutes": restaurant.avg_prep_minutes + round(distance * MINUTES_PER_KM),
        "detail": "Delivery available.",
    }
