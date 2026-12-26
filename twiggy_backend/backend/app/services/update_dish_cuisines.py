
from sqlalchemy.orm import Session

from backend.app.core.database import SessionLocal
from backend.app.models.entities import Dish


CUISINE_RULES = {
    # South Indian
    "Masala Dosa": "South Indian",
    "Idli Sambar": "South Indian",

    # North Indian
    "Paneer Tikka": "North Indian",
    "Hara Bhara Kebab": "North Indian",
    "Veg Seekh Kebab": "North Indian",
    "Chicken Tikka": "North Indian",
    "Dal Tadka": "North Indian",
    "Paneer Butter Masala": "North Indian",
    "Veg Kadai": "North Indian",
    "Chicken Curry": "North Indian",
    "Mushroom Masala": "North Indian",
    "Butter Naan": "North Indian",
    "Tandoori Roti": "North Indian",
    "Garlic Naan": "North Indian",
    "Jeera Rice": "North Indian",
    "Paneer Pulao": "North Indian",

    # Chinese
    "Veg Hakka Noodles": "Chinese",
    "Chilli Chicken": "Chinese",
    "Egg Fried Rice": "Chinese",
    "Crispy Corn": "Chinese",

    # Biryani
    "Veg Biryani": "Biryani",
    "Chicken Biryani": "Biryani",
    "Paneer Biryani": "Biryani",

    # Pizza
    "Chicken Pizza": "Pizza",
    "Farmhouse Pizza": "Pizza",
    "Margherita Pizza": "Pizza",

    # Healthy
    "Fresh Fruit Bowl": "Healthy",
    "Fruit Bowl": "Healthy",
    "Veg Salad Bowl": "Healthy",
    "Paneer Rice Bowl": "Healthy",

    # Desserts
    "Chocolate Brownie": "Desserts",
    "Vanilla Ice Cream": "Desserts",
    "Brownie": "Desserts",
    "Chocolate Cake": "Desserts",
}


def update_dish_cuisines(db: Session):
    dishes = db.query(Dish).all()

    updated = 0
    unmatched = []

    for dish in dishes:
        cuisine = CUISINE_RULES.get(dish.name)

        if cuisine:
            dish.cuisine = cuisine
            updated += 1
        else:
            unmatched.append(dish.name)

    db.commit()

    print("\n===== DISH CUISINE UPDATE =====")
    print("Total dishes:", len(dishes))
    print("Updated dishes:", updated)
    print("Unmatched dishes:", len(unmatched))

    distribution = {}

    for dish in db.query(Dish).all():
        distribution[dish.cuisine] = (
            distribution.get(dish.cuisine, 0) + 1
        )

    print("\nCuisine distribution:")

    for cuisine, count in sorted(distribution.items()):
        print(f"{cuisine}: {count}")

    if unmatched:
        print("\nUnmatched dish names:")
        for name in sorted(set(unmatched)):
            print("-", name)


if __name__ == "__main__":
    db = SessionLocal()

    try:
        update_dish_cuisines(db)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
