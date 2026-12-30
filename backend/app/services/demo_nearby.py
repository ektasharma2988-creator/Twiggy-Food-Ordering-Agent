"""Made-up restaurants around Nizamabad so distance filters can be demonstrated.

Every one is named "Demo ..." and tagged "demo". Set SEED_DEMO_NEARBY=false to
stop creating them.
"""
import math

from backend.app.core.database import SessionLocal
from backend.app.models.entities import DeliveryCoverage, Dish, Restaurant

CITY, STATE = "Nizamabad", "Telangana"
CENTRE = (18.6725, 78.0941)
PIN_CODES = ("503001", "503002", "503003")

# name, cuisine, km from the centre, compass bearing, rating
RESTAURANTS = [
    ("Demo Tiffin House", "South Indian", 0.5, 20, 4.4),
    ("Demo Biryani Point", "Biryani", 0.9, 140, 4.2),
    ("Demo Punjabi Rasoi", "North Indian", 2.0, 260, 4.1),
    ("Demo Wok Corner", "Chinese", 2.7, 60, 3.9),
    ("Demo Pizza Stop", "Pizza", 3.8, 190, 4.0),
    ("Demo Green Bowl", "Healthy", 4.6, 310, 4.5),
    ("Demo Sweet Lane", "Desserts", 7.0, 100, 4.3),
    ("Demo Highway Dhaba", "North Indian", 9.3, 230, 3.8),
]

# name, price, cuisine, veg, jain, allergens
MENU = [
    ("Demo Jain Thali", 180, "North Indian", True, True, ["Dairy"]),
    ("Demo Butter Chicken", 260, "North Indian", False, False, ["Dairy"]),
    ("Demo Plain Dosa", 80, "South Indian", True, True, []),
    ("Demo Idli Sambar", 60, "South Indian", True, False, []),
    ("Demo Veg Hakka Noodles", 140, "Chinese", True, False, ["Gluten"]),
    ("Demo Chilli Chicken", 210, "Chinese", False, False, ["Soy"]),
    ("Demo Margherita Pizza", 220, "Pizza", True, False, ["Dairy", "Gluten"]),
    ("Demo Chicken Biryani", 240, "Biryani", False, False, []),
    ("Demo Veg Biryani", 170, "Biryani", True, False, []),
    ("Demo Sprout Salad", 110, "Healthy", True, True, []),
    ("Demo Fruit Bowl", 130, "Healthy", True, True, []),
    ("Demo Rasmalai", 90, "Desserts", True, True, ["Dairy"]),
]


def _point(distance_km, bearing):
    angle = math.radians(bearing)
    return (
        CENTRE[0] + distance_km * math.cos(angle) / 111.2,
        CENTRE[1] + distance_km * math.sin(angle) / (111.2 * math.cos(math.radians(CENTRE[0]))),
    )


def seed_demo_nearby():
    db = SessionLocal()
    try:
        if db.query(Restaurant).filter(Restaurant.city == CITY, Restaurant.name.like("Demo %")).count():
            return
        for index, (name, cuisine, distance, bearing, rating) in enumerate(RESTAURANTS):
            latitude, longitude = _point(distance, bearing)
            restaurant = Restaurant(
                name=name, cuisine=cuisine, city=CITY, rating=rating, is_sample=True,
                address=f"Demo address, {CITY}", latitude=latitude, longitude=longitude,
                distance_km=distance, avg_prep_minutes=15 + index, tags=["demo"],
                description="Made-up restaurant for demonstration.",
            )
            # The house speciality plus a rotating half of the rest.
            own = [item for item in MENU if item[2] == cuisine]
            rest = [item for item in MENU if item[2] != cuisine]
            for dish, price, kind, veg, jain, allergens in own + rest[index % 2::2]:
                restaurant.dishes.append(Dish(
                    name=dish, price=price, cuisine=kind, is_veg=veg,
                    is_jain_friendly=jain, allergens=allergens,
                ))
            db.add(restaurant)
        for pin in PIN_CODES:
            if not db.query(DeliveryCoverage).filter(DeliveryCoverage.postal_code == pin).first():
                db.add(DeliveryCoverage(postal_code=pin, city=CITY, state=STATE, is_active=True))
        db.commit()
    finally:
        db.close()
