"""The customer's saved location, and which city's restaurants belong to it."""
from backend.app.core.cities import normalize_city
from backend.app.core.geo import CITY_CENTRES
from backend.app.core.geocoding import haversine_km
from backend.app.models.entities import SavedLocation

FIELDS = ("label", "locality", "city", "state", "postal_code", "latitude", "longitude")
# Suburbs and satellite towns this close to a centre belong to that city.
METRO_KM = 35


def serving_city(place) -> str:
    """The city name to list restaurants for. Works for any place in India."""
    known = normalize_city(place.city) or normalize_city(place.locality)
    if known:
        return known
    for city, (lat, lng) in CITY_CENTRES.items():
        if haversine_km(place.latitude, place.longitude, lat, lng) <= METRO_KM:
            return city
    return (place.city or place.locality or place.label.split(",")[0]).strip()


def store_location(db, user, place) -> None:
    """Save the place on the account. The caller commits."""
    # A new account must be inserted before its location: Postgres checks the key.
    db.flush()
    saved = db.get(SavedLocation, user.id) or SavedLocation(user_id=user.id)
    for field in FIELDS:
        setattr(saved, field, getattr(place, field))
    db.add(saved)
    user.city = serving_city(place)
