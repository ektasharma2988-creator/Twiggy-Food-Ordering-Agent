"""Build the full 120-restaurant catalogue on a brand-new database.

Runs once: only when the database still holds nothing but the starter seed.
Databases with any other content are left untouched.
"""
import csv
import json
from pathlib import Path

from backend.app.core.database import SessionLocal
from backend.app.models.entities import Cart, Dish, Order, Restaurant
from backend.app.services import generate_catalogue as generator
from backend.app.services.apply_curated_menus import DISH_FIELDS, parse_value

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MENU_CSV = PROJECT_ROOT / "twiggy_menu_dry_run_v3.csv"
MANIFEST = (
    PROJECT_ROOT / "frontend" / "public" / "images" / "restaurants" / "manifest.json"
)


def _is_pristine_seed(db):
    return (
        db.query(Restaurant).count() == 5
        and db.query(Dish).count() == 15
        and db.query(Restaurant).filter(Restaurant.name == "Spice Garden").count() == 1
        and db.query(Cart).count() == 0
        and db.query(Order).count() == 0
    )


def bootstrap_catalogue():
    db = SessionLocal()
    try:
        if not _is_pristine_seed(db):
            return

        # One transaction: a failure leaves the starter seed as it was.
        generator.generate_restaurants(db)
        generator.generate_dishes(db)

        restaurants = db.query(Restaurant).order_by(Restaurant.id).all()
        by_position = dict(enumerate(restaurants, start=1))
        for entry in json.loads(MANIFEST.read_text(encoding="utf-8")):
            restaurant = by_position[entry["id"]]
            restaurant.name = entry["name"]
            restaurant.image_url = entry["image_url"]

        dishes = db.query(Dish).order_by(Dish.id).all()
        dish_by_position = dict(enumerate(dishes, start=1))
        with MENU_CSV.open(newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                dish = dish_by_position[int(row["dish_id"])]
                for field in DISH_FIELDS:
                    value = row[f"proposed_{field}"]
                    if field == "image_url" and not value:
                        continue
                    setattr(dish, field, parse_value(field, value))

        db.commit()
        print("Full catalogue ready: 120 restaurants, 3000 dishes.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
