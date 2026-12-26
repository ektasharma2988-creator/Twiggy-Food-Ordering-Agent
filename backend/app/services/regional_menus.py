"""Give every restaurant in the sample catalogue a menu from its own state.

Dishes are updated in place, so there are still 25 per restaurant and dish IDs
do not change. Dish data lives in data/regional_menus.txt.
"""
import sqlite3
import zlib
from datetime import datetime
from pathlib import Path

from backend.app.core.database import SessionLocal, engine
from backend.app.models.entities import CartItem, Dish, Order, Restaurant

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "regional_menus.txt"
MARKER = "regional-menu-v1"
DISHES_PER_RESTAURANT = 25
EXTRA_CODES = ("C", "P", "N", "U")  # city-style extras, not traditional dishes

ORDER = ["S", "T", "M", "R", "B", "H", "D", "V", "C", "P", "N", "U"]
CATEGORY = {
    "S": "Starter", "T": "Breakfast", "M": "Main Course", "R": "Rice",
    "B": "Bread", "H": "Healthy", "D": "Dessert", "V": "Beverage",
    "C": "Chinese", "P": "Pizza", "N": "Main Course", "U": "Main Course",
}
FIXED_CUISINE = {
    "D": "Desserts", "H": "Healthy", "C": "Chinese", "P": "Pizza",
    "N": "North Indian", "U": "South Indian",
}
CALORIES = {
    "S": 260, "T": 280, "M": 380, "R": 450, "B": 180, "H": 170,
    "D": 320, "V": 140, "C": 390, "P": 520, "N": 390, "U": 320,
}
ALLERGENS = {
    "d": "Dairy", "g": "Gluten", "p": "Peanuts", "n": "Tree nuts",
    "s": "Sesame", "f": "Fish", "c": "Shellfish", "e": "Eggs",
    "y": "Soy", "m": "Mustard",
}
HOT_WORDS = ("chilli", "pepper", "laal", "mathania", "kolhapuri", "guntur",
             "schezwan", "kanthari", "chettinad", "thecha", "misal")


def load_menus():
    menus, city = {}, None
    for line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            city, state, label, style = line[1:-1].split("|")
            menus[city] = {"state": state, "label": label, "style": style, "dishes": []}
            continue
        name, diet, code, price, allergens, ingredients = line.split("|")
        menus[city]["dishes"].append({
            "name": name, "diet": diet, "code": code, "price": int(price),
            "allergens": [ALLERGENS[letter] for letter in allergens],
            "ingredients": [item.strip() for item in ingredients.split(",")],
        })
    return menus


def _take(items, count, start):
    return [items[(start + index) % len(items)] for index in range(min(count, len(items)))]


def pick_dishes(menu, slot):
    """Choose 25 dishes for the restaurant in position `slot` of its city."""
    dishes = menu["dishes"]
    extras = []
    for code in EXTRA_CODES:
        options = [d for d in dishes if d["code"] == code]
        if options:
            extras.append(options[slot % len(options)])

    regional = [d for d in dishes if d["code"] not in EXTRA_CODES]
    biryani = [d for d in regional if "Biryani" in d["name"]]
    others = [d for d in regional if d not in biryani]
    desserts = _take([d for d in others if d["code"] == "D"], 3, slot)
    healthy = _take([d for d in others if d["code"] == "H"], 2, slot)
    rest = [d for d in others if d["code"] not in ("D", "H")]
    needed = DISHES_PER_RESTAURANT - len(extras) - len(biryani) - len(desserts) - len(healthy)

    chosen = biryani + desserts + healthy + _take(rest, needed, slot * 7) + extras
    if len({d["name"] for d in chosen}) != DISHES_PER_RESTAURANT:
        raise ValueError(f"Not enough dishes for {menu['state']}")
    # Menu order: by course, vegetarian first.
    return sorted(chosen, key=lambda d: (ORDER.index(d["code"]), d["diet"] in "ne", d["name"]))


def dish_fields(menu, item, slot):
    code, name = item["code"], item["name"]
    if code in FIXED_CUISINE:
        cuisine = FIXED_CUISINE[code]
    elif "Biryani" in name:
        cuisine = "Biryani"
    else:
        cuisine = {"S": "South Indian", "N": "North Indian"}.get(menu["style"], menu["label"])

    text = f"{name} {' '.join(item['ingredients'])}".lower()
    if code in ("D", "V", "B"):
        spice = "Mild"
    else:
        spice = "Hot" if any(word in text for word in HOT_WORDS) else "Medium"

    if code in EXTRA_CODES:
        intro = f"A city-style {name}"
    else:
        intro = f"{name}, a {menu['state']} menu favourite,"

    calories = CALORIES[code] + zlib.crc32(name.encode()) % 80
    veg = item["diet"] in "vj"
    return {
        "name": name,
        "description": f"{intro} made with {', '.join(item['ingredients'])}.",
        "price": float(item["price"] + (slot % 4) * 6),
        "is_veg": veg,
        "is_jain_friendly": item["diet"] == "j",
        "spice_level": spice,
        "allergens": item["allergens"],
        "category": CATEGORY[code],
        "cuisine": cuisine,
        "ingredients": item["ingredients"],
        "calories": calories,
        "protein_g": round(calories * (0.04 if veg else 0.07), 1),
        "carbs_g": round(calories * 0.12, 1),
        "fat_g": round(calories * 0.04, 1),
    }


def _backup_sqlite():
    if engine.url.get_backend_name() != "sqlite" or not engine.url.database:
        return
    path = Path(engine.url.database)
    if not path.exists():
        return
    target = path.with_name(f"{path.stem}_before_regional_{datetime.now():%Y%m%d_%H%M%S}.db")
    source, backup = sqlite3.connect(path), sqlite3.connect(target)
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()
    print(f"Database backed up to {target}")


def apply_regional_menus():
    """Apply once to a full sample catalogue; anything else is left alone."""
    menus = load_menus()
    db = SessionLocal()
    try:
        restaurants = db.query(Restaurant).order_by(Restaurant.id).all()
        if len(restaurants) != 120 or all(MARKER in (r.tags or []) for r in restaurants):
            return
        if not all(r.is_sample and r.city in menus and len(r.dishes) == DISHES_PER_RESTAURANT
                   and all(d.is_sample for d in r.dishes) for r in restaurants):
            print("Regional menus skipped: this is not the untouched sample catalogue.")
            return

        _backup_sqlite()
        slots, changed_ids = {}, []
        for restaurant in restaurants:
            menu = menus[restaurant.city]
            slot = slots.get(restaurant.city, 0)
            slots[restaurant.city] = slot + 1
            dishes = sorted(restaurant.dishes, key=lambda d: d.id)
            for dish, item in zip(dishes, pick_dishes(menu, slot)):
                if dish.name != item["name"]:
                    changed_ids.append(dish.id)
                for field, value in dish_fields(menu, item, slot).items():
                    setattr(dish, field, value)
            restaurant.cuisine = menu["label"]
            restaurant.description = f"Sample {menu['label']} restaurant in {restaurant.city}."
            restaurant.tags = [menu["label"], "Sample Catalogue", MARKER]

        # A cart or unconfirmed preview must not turn into a different dish.
        db.query(CartItem).filter(CartItem.dish_id.in_(changed_ids)).delete(synchronize_session=False)
        db.query(Order).filter(Order.status == "PREVIEWED").update(
            {"status": "EXPIRED"}, synchronize_session=False)
        db.commit()
        print("Regional menus applied to 120 restaurants (3000 dishes).")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
