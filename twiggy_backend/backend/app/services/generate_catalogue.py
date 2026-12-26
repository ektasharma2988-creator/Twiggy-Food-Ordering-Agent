
import random

from sqlalchemy import func

from backend.app.core.database import SessionLocal
from backend.app.models.entities import Restaurant, Dish


# ============================================================
# 1. CATALOGUE TARGETS
# ============================================================

TARGET_RESTAURANTS = 120
RESTAURANTS_PER_CITY = 10
DISHES_PER_RESTAURANT = 25
TARGET_DISHES = 3000


# ============================================================
# 2. CITY INFORMATION
# ============================================================

CITY_DATA = {
    "Hyderabad": {
        "state": "Telangana",
        "localities": ["Madhapur", "Gachibowli", "Kukatpally"],
    },
    "Bengaluru": {
        "state": "Karnataka",
        "localities": ["Indiranagar", "Whitefield", "Koramangala"],
    },
    "Mumbai": {
        "state": "Maharashtra",
        "localities": ["Andheri", "Bandra", "Powai"],
    },
    "Delhi NCR": {
        "state": "Delhi NCR",
        "localities": ["Connaught Place", "Dwarka", "Rohini"],
    },
    "Chennai": {
        "state": "Tamil Nadu",
        "localities": ["T Nagar", "Velachery", "Adyar"],
    },
    "Pune": {
        "state": "Maharashtra",
        "localities": ["Hinjewadi", "Kothrud", "Viman Nagar"],
    },
    "Kolkata": {
        "state": "West Bengal",
        "localities": ["Salt Lake", "Park Street", "New Town"],
    },
    "Ahmedabad": {
        "state": "Gujarat",
        "localities": ["Navrangpura", "Satellite", "Maninagar"],
    },
    "Jaipur": {
        "state": "Rajasthan",
        "localities": ["Malviya Nagar", "Vaishali Nagar", "C Scheme"],
    },
    "Lucknow": {
        "state": "Uttar Pradesh",
        "localities": ["Gomti Nagar", "Hazratganj", "Aliganj"],
    },
    "Kochi": {
        "state": "Kerala",
        "localities": ["Edappally", "Fort Kochi", "Kakkanad"],
    },
    "Chandigarh": {
        "state": "Chandigarh",
        "localities": ["Sector 17", "Sector 22", "Sector 35"],
    },
}


# ============================================================
# 3. RESTAURANT NAMES
# ============================================================

RESTAURANT_BRANDS = [
    "Spice Kitchen",
    "Urban Food House",
    "Royal Flavours",
    "Fresh Plate",
    "Taste Junction",
    "Food Avenue",
    "Grand Kitchen",
    "Golden Spoon",
    "Delight Restaurant",
    "Heritage Foods",
]


CUISINES = [
    "Indian",
    "North Indian",
    "South Indian",
    "Chinese",
    "Italian",
    "Continental",
    "Healthy",
    "Biryani",
    "Street Food",
    "Desserts",
]


# ============================================================
# 4. DISH CATALOGUE
# ============================================================

DISH_TEMPLATES = [
    ("Paneer Tikka", "Starter", True, False),
    ("Hara Bhara Kebab", "Starter", True, True),
    ("Veg Seekh Kebab", "Starter", True, False),
    ("Chicken Tikka", "Starter", False, False),
    ("Crispy Corn", "Starter", True, True),

    ("Dal Tadka", "Main Course", True, False),
    ("Paneer Butter Masala", "Main Course", True, False),
    ("Veg Kadai", "Main Course", True, False),
    ("Chicken Curry", "Main Course", False, False),
    ("Mushroom Masala", "Main Course", True, False),

    ("Veg Biryani", "Rice", True, False),
    ("Chicken Biryani", "Rice", False, False),
    ("Jeera Rice", "Rice", True, True),
    ("Paneer Pulao", "Rice", True, False),
    ("Egg Fried Rice", "Rice", False, False),

    ("Butter Naan", "Bread", True, False),
    ("Tandoori Roti", "Bread", True, True),
    ("Garlic Naan", "Bread", True, False),
    ("Masala Dosa", "South Indian", True, False),
    ("Idli Sambar", "South Indian", True, True),

    ("Veg Hakka Noodles", "Chinese", True, False),
    ("Chilli Chicken", "Chinese", False, False),
    ("Fresh Fruit Bowl", "Healthy", True, True),
    ("Chocolate Brownie", "Dessert", True, False),
    ("Vanilla Ice Cream", "Dessert", True, False),
]


# ============================================================
# 5. GENERATE DISH INFORMATION
# ============================================================

def make_dish_data(index, city_index):
    name, category, is_veg, is_jain = DISH_TEMPLATES[index]

    random.seed(1000 + city_index * 100 + index)

    price = 100 + (index * 15) + (city_index * 3)

    calories = random.randint(150, 650)
    protein = round(random.uniform(3, 30), 1)
    carbs = round(random.uniform(10, 85), 1)
    fat = round(random.uniform(2, 35), 1)

    if is_veg:
        ingredients = ["Vegetables", "Spices", "Cooking oil"]
    else:
        ingredients = ["Chicken or egg", "Spices", "Cooking oil"]

    allergens = []

    if index % 3 == 0:
        allergens.append("Dairy")

    if index % 5 == 0:
        allergens.append("Gluten")

    if index % 7 == 0:
        allergens.append("Peanuts")

    return {
        "name": name,
        "description": (
            f"Sample {name} prepared with selected ingredients "
            f"and traditional flavours."
        ),
        "price": float(price),
        "is_veg": is_veg,
        "is_jain_friendly": is_jain,
        "spice_level": ["Mild", "Medium", "Hot"][index % 3],
        "allergens": allergens,
        "prep_time_minutes": 15 + (index % 20),
        "available": True,

        "category": category,
        "image_url": None,
        "ingredients": ingredients,
        "portion_size": "1 serving",

        # Illustrative sample estimates, not verified nutrition data.
        "calories": calories,
        "protein_g": protein,
        "carbs_g": carbs,
        "fat_g": fat,

        "customization_options": {
            "spice": ["Mild", "Medium", "Hot"],
            "special_instructions": True,
        },
        "add_ons": [
            {"name": "Extra portion", "price": 30},
            {"name": "Extra topping", "price": 20},
        ],

        "is_sample": True,
    }


# ============================================================
# 6. CREATE MISSING RESTAURANTS
# ============================================================

def generate_restaurants(db):
    print("\nGenerating restaurants...")

    city_names = list(CITY_DATA.keys())

    existing_restaurants = db.query(Restaurant).all()

    # Reject unexpected cities instead of silently misclassifying them.
    unexpected_cities = sorted({
        restaurant.city
        for restaurant in existing_restaurants
        if restaurant.city not in CITY_DATA
    })

    if unexpected_cities:
        raise ValueError(
            f"Restaurants found in unsupported cities: {unexpected_cities}"
        )

    for city_index, city in enumerate(city_names):
        city_info = CITY_DATA[city]

        city_restaurants = db.query(Restaurant).filter(
            Restaurant.city == city
        ).order_by(Restaurant.id).all()

        existing_count = len(city_restaurants)

        if existing_count > RESTAURANTS_PER_CITY:
            raise ValueError(
                f"{city} already has {existing_count} restaurants. "
                f"Maximum allowed is {RESTAURANTS_PER_CITY}."
            )

        existing_names = {
            restaurant.name for restaurant in city_restaurants
        }

        for slot in range(existing_count, RESTAURANTS_PER_CITY):
            brand = RESTAURANT_BRANDS[slot]
            restaurant_name = f"{brand} {city}"

            if restaurant_name in existing_names:
                raise ValueError(
                    f"Duplicate restaurant name: {restaurant_name}"
                )

            locality = city_info["localities"][slot % 3]
            cuisine = CUISINES[slot]

            restaurant = Restaurant(
                name=restaurant_name,
                cuisine=cuisine,
                city=city,
                address=f"{locality}, {city}, {city_info['state']}",

                rating=round(4.0 + ((slot % 10) * 0.1), 1),
                is_open=True,
                accepts_orders=True,
                avg_prep_minutes=20 + (slot * 2),
                distance_km=round(1.0 + (slot * 0.5), 1),

                description=(
                    f"Sample {cuisine} restaurant in {locality}, {city}."
                ),

                phone=None,
                image_url=None,
                opening_time="10:00",
                closing_time="23:00",
                minimum_order=100.0,
                delivery_fee=30.0,
                latitude=None,
                longitude=None,
                tags=[cuisine, "Sample Catalogue"],
                is_sample=True,
            )

            db.add(restaurant)
            existing_names.add(restaurant_name)

        print(
            f"{city}: {existing_count} existing, "
            f"{RESTAURANTS_PER_CITY - existing_count} to be added"
        )

    db.flush()

    total = db.query(Restaurant).count()

    if total != TARGET_RESTAURANTS:
        raise ValueError(
            f"Expected {TARGET_RESTAURANTS} restaurants, found {total}."
        )

    for city in city_names:
        count = db.query(Restaurant).filter(
            Restaurant.city == city
        ).count()

        if count != RESTAURANTS_PER_CITY:
            raise ValueError(
                f"{city} has {count} restaurants instead of "
                f"{RESTAURANTS_PER_CITY}."
            )

    print(f"Restaurant validation passed: {total}")


# ============================================================
# 7. CREATE EXACTLY 25 DISHES PER RESTAURANT
# ============================================================

def generate_dishes(db):
    print("\nGenerating dishes...")

    city_names = list(CITY_DATA.keys())

    restaurants = db.query(Restaurant).order_by(
        Restaurant.id
    ).all()

    for restaurant in restaurants:
        city_index = city_names.index(restaurant.city)

        existing_dishes = db.query(Dish).filter(
            Dish.restaurant_id == restaurant.id
        ).all()

        existing_names = {
            dish.name for dish in existing_dishes
        }

        existing_count = len(existing_dishes)

        if existing_count > DISHES_PER_RESTAURANT:
            raise ValueError(
                f"{restaurant.name} already has {existing_count} dishes. "
                f"Maximum allowed is {DISHES_PER_RESTAURANT}."
            )

        missing_count = DISHES_PER_RESTAURANT - existing_count
        added_count = 0

        for index in range(len(DISH_TEMPLATES)):
            if added_count >= missing_count:
                break

            dish_data = make_dish_data(index, city_index)

            if dish_data["name"] in existing_names:
                continue

            dish = Dish(
                restaurant_id=restaurant.id,
                **dish_data
            )

            db.add(dish)
            existing_names.add(dish_data["name"])
            added_count += 1

        if added_count != missing_count:
            raise ValueError(
                f"Could not add enough unique dishes to "
                f"{restaurant.name}."
            )

        print(
            f"{restaurant.name}: "
            f"{existing_count} existing + {added_count} new"
        )

    db.flush()

    # Validate every restaurant has exactly 25 dishes.
    for restaurant in restaurants:
        count = db.query(Dish).filter(
            Dish.restaurant_id == restaurant.id
        ).count()

        if count != DISHES_PER_RESTAURANT:
            raise ValueError(
                f"{restaurant.name} has {count} dishes instead of 25."
            )

    total_dishes = db.query(Dish).count()

    if total_dishes != TARGET_DISHES:
        raise ValueError(
            f"Expected {TARGET_DISHES} dishes, found {total_dishes}."
        )

    print(f"Dish validation passed: {total_dishes}")


# ============================================================
# 8. FINAL DATABASE REPORT
# ============================================================

def print_report(db):
    print("\n" + "=" * 55)
    print("          TWIGGY CATALOGUE REPORT")
    print("=" * 55)

    restaurant_count = db.query(Restaurant).count()
    dish_count = db.query(Dish).count()

    print(f"Total restaurants : {restaurant_count}")
    print(f"Total dishes      : {dish_count}")

    print("\nRestaurants by city:")

    for city in CITY_DATA:
        count = db.query(Restaurant).filter(
            Restaurant.city == city
        ).count()

        print(f"{city:15} : {count}")

    print("\nDish count per restaurant:")

    results = (
        db.query(
            Restaurant.name,
            func.count(Dish.id)
        )
        .outerjoin(Dish, Dish.restaurant_id == Restaurant.id)
        .group_by(Restaurant.id, Restaurant.name)
        .order_by(Restaurant.id)
        .all()
    )

    for restaurant_name, count in results:
        print(f"{restaurant_name:35} : {count}")

    print("=" * 55)


# ============================================================
# 9. MAIN EXECUTION
# ============================================================

def main():
    db = SessionLocal()

    try:
        print("\n==============================================")
        print("       TWIGGY CATALOGUE GENERATOR")
        print("==============================================")

        print("\nStarting database validation...")

        generate_restaurants(db)
        generate_dishes(db)

        # Commit only after every validation succeeds.
        db.commit()

        print_report(db)

        print("\nSUCCESS!")
        print("120 restaurants and 3,000 dishes are ready.")

    except Exception as error:
        db.rollback()

        print("\nCATALOGUE GENERATION FAILED.")
        print("Database changes from this run were rolled back.")
        print(f"Reason: {error}")

        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
