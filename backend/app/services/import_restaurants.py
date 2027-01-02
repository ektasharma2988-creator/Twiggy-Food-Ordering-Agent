"""Add restaurants you have verified yourself, with their real coordinates.

    python -m backend.app.services.import_restaurants restaurants.csv dishes.csv

Re-running updates rows with the same restaurant name and city.
"""
import csv
import sys

from backend.app.core.database import SessionLocal, init_db
from backend.app.models.entities import DeliveryCoverage, Dish, Restaurant, RestaurantDelivery


def _yes(value):
    return value.strip().lower() in ("yes", "true", "1")


def _rows(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return [{key: (value or "").strip() for key, value in row.items()} for row in csv.DictReader(handle)]


def _find(db, name, city):
    return db.query(Restaurant).filter(Restaurant.name == name, Restaurant.city == city).first()


def import_files(db, restaurants_path, dishes_path):
    for row in _rows(restaurants_path):
        latitude, longitude = float(row["latitude"]), float(row["longitude"])
        if not (6 <= latitude <= 38 and 68 <= longitude <= 98):
            raise ValueError(f"{row['name']}: coordinates are outside India")
        restaurant = _find(db, row["name"], row["city"]) or Restaurant(name=row["name"], city=row["city"])
        if restaurant.id and restaurant.is_sample:
            raise ValueError(f"{row['name']}: a sample restaurant already has this name")
        restaurant.cuisine = row["cuisine"]
        restaurant.address = row["address"]
        restaurant.latitude, restaurant.longitude = latitude, longitude
        restaurant.rating = float(row.get("rating") or 0)
        restaurant.avg_prep_minutes = int(row.get("avg_prep_minutes") or 20)
        restaurant.phone = row.get("phone", "")
        restaurant.is_sample = False
        if row.get("delivery_radius_km"):
            radius = float(row["delivery_radius_km"])
            if not 0 < radius <= 10:
                raise ValueError(f"{row['name']}: delivery_radius_km must be above 0 and at most 10")
            restaurant.delivery = restaurant.delivery or RestaurantDelivery()
            restaurant.delivery.radius_km = radius
        db.add(restaurant)
        db.flush()

        pins = [pin.strip() for pin in row.get("delivery_pin_codes", "").split(";") if pin.strip()]
        for pin in pins:
            if not db.query(DeliveryCoverage).filter(DeliveryCoverage.postal_code == pin).first():
                db.add(DeliveryCoverage(postal_code=pin, city=row["city"], state=row["state"]))
                db.flush()

    for row in _rows(dishes_path):
        restaurant = _find(db, row["restaurant_name"], row["city"])
        if not restaurant or restaurant.is_sample:
            raise ValueError(f"No verified restaurant {row['restaurant_name']} in {row['city']}")
        dish = db.query(Dish).filter(Dish.restaurant_id == restaurant.id, Dish.name == row["name"]).first()
        dish = dish or Dish(restaurant_id=restaurant.id, name=row["name"])
        dish.price = float(row["price"])
        dish.cuisine = row["cuisine"]
        dish.is_veg = _yes(row["is_veg"])
        dish.is_jain_friendly = _yes(row["is_jain_friendly"])
        if dish.is_jain_friendly and not dish.is_veg:
            raise ValueError(f"{dish.name}: a Jain dish must be vegetarian")
        dish.allergens = [a.strip() for a in row.get("allergens", "").split(";") if a.strip()]
        dish.is_sample = False
        db.add(dish)
    db.commit()


if __name__ == "__main__":
    init_db()
    session = SessionLocal()
    try:
        import_files(session, sys.argv[1], sys.argv[2])
        print("Import complete.")
    finally:
        session.close()
