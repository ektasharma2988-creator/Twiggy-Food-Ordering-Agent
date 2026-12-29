"""Map positions. City centres are real; restaurant positions are sample data."""
import math

CITY_CENTRES = {
    "Hyderabad": (17.385, 78.4867), "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.076, 72.8777), "Delhi NCR": (28.6139, 77.209),
    "Chennai": (13.0827, 80.2707), "Pune": (18.5204, 73.8567),
    "Kolkata": (22.5726, 88.3639), "Ahmedabad": (23.0225, 72.5714),
    "Jaipur": (26.9124, 75.7873), "Lucknow": (26.8467, 80.9462),
    "Kochi": (9.9312, 76.2673), "Chandigarh": (30.7333, 76.7794),
}


def restaurant_location(restaurant):
    """A repeatable sample point, distance_km from the city centre.

    The catalogue has no real coordinates. Replace this when it does.
    """
    if getattr(restaurant, "latitude", None) is not None and getattr(restaurant, "longitude", None) is not None:
        return restaurant.latitude, restaurant.longitude
    centre = CITY_CENTRES.get(restaurant.city)
    if centre is None:
        return None, None
    distance = restaurant.distance_km or 2.0
    angle = math.radians(restaurant.id * 137.5)
    latitude = centre[0] + distance * math.cos(angle) / 111.0
    longitude = centre[1] + distance * math.sin(angle) / (111.0 * math.cos(math.radians(centre[0])))
    return round(latitude, 6), round(longitude, 6)
