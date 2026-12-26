
import csv
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

from backend.app.core.database import SessionLocal
from backend.app.models.entities import Restaurant, Dish, CartItem


# ============================================================
# DRY-RUN ONLY
# This script NEVER writes to the database.
# ============================================================

REPORT_FILE = Path("twiggy_menu_dry_run_v3.csv")

EXPECTED_RESTAURANTS = 120
EXPECTED_DISHES = 3000
DISHES_PER_RESTAURANT = 25


# Every Dish attribute managed by this curation process.
DISH_FIELDS = [
    "name",
    "description",
    "price",
    "is_veg",
    "is_jain_friendly",
    "spice_level",
    "allergens",
    "prep_time_minutes",
    "available",
    "category",
    "cuisine",
    "image_url",
    "ingredients",
    "portion_size",
    "calories",
    "protein_g",
    "carbs_g",
    "fat_g",
    "customization_options",
    "add_ons",
    "is_sample",
]


# ============================================================
# DISH NAME POOLS
# ============================================================

DISH_POOLS = {
    "North Indian": [
        "Paneer Tikka",
        "Hara Bhara Kebab",
        "Veg Seekh Kebab",
        "Chicken Tikka",
        "Dal Tadka",
        "Paneer Butter Masala",
        "Veg Kadai",
        "Chicken Curry",
        "Mushroom Masala",
        "Butter Naan",
        "Tandoori Roti",
        "Garlic Naan",
    ],

    "South Indian": [
        "Masala Dosa",
        "Idli Sambar",
        "Medu Vada",
        "Uttapam",
        "Rava Dosa",
        "Mysore Masala Dosa",
        "Pongal",
        "Lemon Rice",
        "Curd Rice",
        "Sambar Vada",
        "Vegetable Upma",
        "Coconut Rice",
    ],

    "Chinese": [
        "Veg Hakka Noodles",
        "Chilli Chicken",
        "Egg Fried Rice",
        "Crispy Corn",
        "Veg Manchurian",
        "Chicken Manchurian",
        "Schezwan Fried Rice",
        "Spring Rolls",
        "Chilli Paneer",
        "Hot Garlic Noodles",
        "Schezwan Noodles",
        "Manchow Soup",
    ],

    "Pizza": [
        "Margherita Pizza",
        "Farmhouse Pizza",
        "Chicken Pizza",
        "Penne Alfredo Pasta",
        "Arrabbiata Pasta",
        "White Sauce Pasta",
        "Garlic Bread",
        "Cheese Garlic Bread",
        "Veg Lasagna",
        "Mushroom Pasta",
        "Bruschetta",
        "Four Cheese Pizza",
        "BBQ Chicken Pizza",
        "Peri Peri Paneer Pizza",
        "Pesto Pasta",
    ],

    "Biryani": [
        "Veg Biryani",
        "Chicken Biryani",
        "Paneer Biryani",
        "Veg Hyderabadi Dum Biryani",
        "Egg Biryani",
        "Mushroom Biryani",
        "Chicken 65 Biryani",
        "Paneer Tikka Biryani",
        "Jeera Rice",
        "Mirchi Ka Salan",
        "Boondi Raita",
        "Bagara Baingan",
    ],

    "Healthy": [
        "Fresh Fruit Bowl",
        "Veg Salad Bowl",
        "Paneer Rice Bowl",
        "Fruit Bowl",
        "Quinoa Salad",
        "Sprouts Salad",
        "Grilled Paneer Bowl",
        "Brown Rice Bowl",
        "Oats Bowl",
        "Chickpea Salad",
        "Steamed Vegetable Bowl",
        "Protein Bowl",
    ],

    "Desserts": [
        "Chocolate Brownie",
        "Vanilla Ice Cream",
        "Chocolate Cake",
        "Brownie",
        "Gulab Jamun",
        "Rasmalai",
        "Chocolate Mousse",
        "Cheesecake",
        "Red Velvet Cake",
        "Kulfi",
        "Fruit Custard",
        "Caramel Pudding",
    ],
}


# ============================================================
# RESTAURANT MENU PROFILES
# Every profile totals exactly 25 dishes.
# Restaurant.cuisine is never changed.
# ============================================================

PROFILES = {
    "North Indian": [
        ("North Indian", 12),
        ("Biryani", 4),
        ("Chinese", 3),
        ("Healthy", 3),
        ("Desserts", 3),
    ],

    "South Indian": [
        ("South Indian", 12),
        ("North Indian", 4),
        ("Healthy", 4),
        ("Chinese", 2),
        ("Desserts", 3),
    ],

    "Chinese": [
        ("Chinese", 12),
        ("North Indian", 3),
        ("Healthy", 3),
        ("Pizza", 4),
        ("Desserts", 3),
    ],

    "Pizza": [
        ("Pizza", 12),
        ("Healthy", 4),
        ("Chinese", 3),
        ("North Indian", 3),
        ("Desserts", 3),
    ],

    "Italian": [
        ("Pizza", 15),
        ("Healthy", 3),
        ("Desserts", 3),
        ("Chinese", 2),
        ("North Indian", 2),
    ],

    "Continental": [
        ("Healthy", 8),
        ("Pizza", 5),
        ("North Indian", 4),
        ("Chinese", 4),
        ("Desserts", 4),
    ],

    "Healthy": [
        ("Healthy", 12),
        ("South Indian", 5),
        ("North Indian", 3),
        ("Pizza", 2),
        ("Desserts", 3),
    ],

    "Biryani": [
        ("Biryani", 12),
        ("North Indian", 5),
        ("Chinese", 2),
        ("Healthy", 3),
        ("Desserts", 3),
    ],

    "Desserts": [
        ("Desserts", 12),
        ("Healthy", 5),
        ("North Indian", 3),
        ("Pizza", 2),
        ("South Indian", 3),
    ],

    "Street Food": [
        ("South Indian", 8),
        ("North Indian", 7),
        ("Chinese", 5),
        ("Healthy", 3),
        ("Desserts", 2),
    ],

    "Indian": [
        ("North Indian", 10),
        ("South Indian", 5),
        ("Biryani", 4),
        ("Chinese", 3),
        ("Desserts", 3),
    ],
}


# ============================================================
# FOOD CLASSIFICATION KEYWORDS
# ============================================================

NON_VEG_WORDS = (
    "chicken",
    "mutton",
    "lamb",
    "fish",
    "prawn",
    "shrimp",
    "egg",
)


DAIRY_WORDS = (
    "paneer",
    "cheese",
    "butter",
    "cream",
    "milk",
    "curd",
    "yogurt",
    "yoghurt",
    "ice cream",
    "rasmalai",
    "kulfi",
    "ghee",
)


GLUTEN_WORDS = (
    "naan",
    "roti",
    "pasta",
    "noodles",
    "bread",
    "pizza",
    "lasagna",
    "bruschetta",
    "wheat",
    "maida",
    "flour",
)


SOY_WORDS = (
    "soy",
    "soy sauce",
    "soya",
)


# ============================================================
# COMMON HELPERS
# ============================================================

def contains_any(value, words):
    """Return True when any keyword occurs in the supplied text."""

    value = str(value).lower()
    return any(word in value for word in words)


def build_allergens(name, ingredients):
    """
    Generate illustrative allergen labels using both the dish
    name and generated ingredient list.

    These are sample estimates, NOT verified allergen declarations.
    Actual recipes and cross-contact risks must be checked.
    """

    source = " ".join(
        [str(name)]
        + [str(item) for item in ingredients]
    ).lower()

    allergens = []

    if contains_any(source, DAIRY_WORDS):
        allergens.append("Dairy")

    if contains_any(source, GLUTEN_WORDS):
        allergens.append("Gluten")

    if contains_any(source, SOY_WORDS):
        allergens.append("Soy")

    if contains_any(source, ("egg",)):
        allergens.append("Egg")

    return list(dict.fromkeys(allergens))


# ============================================================
# INGREDIENT GENERATION
# ============================================================

def build_ingredients(name, cuisine):
    """
    Build illustrative ingredient lists for sample catalogue entries.

    These are generated examples, not verified restaurant recipes.
    """

    lowered = name.lower()
    ingredients = []

    if "chicken" in lowered:
        ingredients.append("Chicken")

    elif "mutton" in lowered or "lamb" in lowered:
        ingredients.append("Mutton")

    elif "fish" in lowered:
        ingredients.append("Fish")

    elif "prawn" in lowered or "shrimp" in lowered:
        ingredients.append("Prawns")

    elif "egg" in lowered:
        ingredients.append("Egg")

    elif "paneer" in lowered:
        ingredients.append("Paneer")

    elif "mushroom" in lowered:
        ingredients.append("Mushrooms")

    elif "fruit" in lowered:
        ingredients.append("Seasonal fruits")

    elif "veg hyderabadi dum biryani" in lowered:
        ingredients.extend([
            "Mixed vegetables",
            "Carrots",
            "Green peas",
            "Beans",
        ])

    elif "rice" in lowered or "biryani" in lowered:
        ingredients.append("Rice")

    elif "noodles" in lowered:
        ingredients.append("Noodles")

    elif "pasta" in lowered or "lasagna" in lowered:
        ingredients.append("Pasta")

    elif "pizza" in lowered:
        ingredients.extend([
            "Pizza base",
            "Tomato sauce",
        ])

    elif cuisine == "Desserts":
        ingredients.append("Dessert ingredients")

    else:
        ingredients.append("Fresh vegetables")

    if cuisine == "South Indian":
        ingredients.extend([
            "Rice batter",
            "South Indian spices",
        ])

    elif cuisine == "Chinese":
        ingredients.extend([
            "Vegetables",
            "Chinese sauces",
        ])

    elif cuisine == "Pizza":
        if "pizza" in lowered:
            ingredients.extend([
                "Pizza base",
                "Tomato sauce",
            ])

        elif "pasta" in lowered or "lasagna" in lowered:
            ingredients.append("Italian herbs")

        else:
            ingredients.append("Italian herbs")

        # The sample Pizza/Italian pool assumes cheese is used.
        ingredients.append("Cheese")

    elif cuisine == "Biryani":
        ingredients.extend([
            "Basmati rice",
            "Biryani spices",
        ])

    elif cuisine == "Healthy":
        ingredients.extend([
            "Fresh vegetables",
            "Herbs",
        ])

    elif cuisine == "North Indian":
        ingredients.extend([
            "Indian spices",
            "Cooking oil",
        ])

    return list(dict.fromkeys(ingredients))


# ============================================================
# GENERATE COMPLETE DISH DATA
# ============================================================

def make_dish_data(name, cuisine):
    """
    Generate complete illustrative sample catalogue attributes.

    Ingredients and nutrition values are estimates.
    They are not verified restaurant recipes or nutritional labels.
    """

    lowered = name.lower()
    name_number = sum(ord(char) for char in name)

    is_veg = not contains_any(name, NON_VEG_WORDS)

    # --------------------------------------------------------
    # Category and base price
    # --------------------------------------------------------

    if cuisine == "Desserts":
        category = "Dessert"
        base_price = 130

    elif cuisine == "Pizza":

        if "pizza" in lowered:
            category = "Pizza"

        elif "pasta" in lowered or "lasagna" in lowered:
            category = "Pasta"

        else:
            category = "Starter"

        base_price = 180

    elif cuisine == "Biryani":

        if "biryani" in lowered:
            category = "Biryani"

        elif "rice" in lowered:
            category = "Rice"

        else:
            category = "Side Dish"

        base_price = 180

    elif cuisine == "Healthy":
        category = "Healthy Bowl"
        base_price = 140

    elif cuisine == "Chinese":

        if "soup" in lowered:
            category = "Soup"

        elif "roll" in lowered or "corn" in lowered:
            category = "Starter"

        else:
            category = "Main Course"

        base_price = 130

    elif cuisine == "South Indian":

        if any(
            word in lowered
            for word in ("dosa", "idli", "vada", "upma", "pongal")
        ):
            category = "Breakfast"

        else:
            category = "Rice"

        base_price = 100

    else:

        if any(word in lowered for word in ("naan", "roti")):
            category = "Bread"

        elif any(word in lowered for word in ("tikka", "kebab")):
            category = "Starter"

        else:
            category = "Main Course"

        base_price = 140

    price = float(base_price + (name_number % 71))

    # --------------------------------------------------------
    # Ingredients and allergens
    # --------------------------------------------------------

    ingredients = build_ingredients(name, cuisine)

    allergens = build_allergens(
        name,
        ingredients,
    )

    # Jain suitability is deliberately conservative.
    # It must be verified against actual ingredients and preparation.
    is_jain_friendly = False

    # --------------------------------------------------------
    # Illustrative sample nutrition
    # --------------------------------------------------------

    calories = 180 + (name_number % 370)

    protein = round(
        5 + (name_number % 180) / 10,
        1,
    )

    carbs = round(
        15 + (name_number % 450) / 10,
        1,
    )

    fat = round(
        4 + (name_number % 160) / 10,
        1,
    )

    # --------------------------------------------------------
    # Spice level
    # --------------------------------------------------------

    if cuisine in ("Desserts", "Healthy"):
        spice_level = "Mild"

    elif contains_any(
        name,
        ("chilli", "schezwan", "peri peri", "hot garlic"),
    ):
        spice_level = "Hot"

    else:
        spice_level = "Medium"

    # --------------------------------------------------------
    # Return complete dish attributes
    # --------------------------------------------------------

    return {
        "name": name,

        "description": (
            f"{name} prepared in a {cuisine.lower()} style. "
            "Ingredients and preparation may vary."
        ),

        "price": price,
        "is_veg": is_veg,
        "is_jain_friendly": is_jain_friendly,
        "spice_level": spice_level,
        "allergens": allergens,
        "prep_time_minutes": 15 + (name_number % 21),
        "available": True,
        "category": category,
        "cuisine": cuisine,
        "image_url": "",
        "ingredients": ingredients,
        "portion_size": "1 serving",

        "calories": calories,
        "protein_g": protein,
        "carbs_g": carbs,
        "fat_g": fat,

        "customization_options": {
            "spice": [
                "Mild",
                "Medium",
                "Hot",
            ],
            "special_instructions": True,
        },

        "add_ons": [
            {
                "name": "Extra portion",
                "price": 30.0,
            },
            {
                "name": "Extra topping",
                "price": 20.0,
            },
        ],

        "is_sample": True,
    }


# ============================================================
# VALIDATE MENU CONFIGURATION
# ============================================================

def validate_configuration():

    for cuisine, pool in DISH_POOLS.items():

        if len(pool) != len(set(pool)):
            raise ValueError(
                f"Duplicate dish names in DISH_POOLS[{cuisine}]"
            )

    for primary_cuisine, profile in PROFILES.items():

        total = sum(
            quantity
            for _, quantity in profile
        )

        if total != DISHES_PER_RESTAURANT:
            raise ValueError(
                f"{primary_cuisine} profile has {total} dishes, "
                f"expected {DISHES_PER_RESTAURANT}"
            )

        profile_cuisines = [
            cuisine
            for cuisine, _ in profile
        ]

        if len(profile_cuisines) != len(set(profile_cuisines)):
            raise ValueError(
                f"{primary_cuisine} profile contains duplicate cuisines"
            )

        for cuisine, quantity in profile:

            if cuisine not in DISH_POOLS:
                raise ValueError(
                    f"{primary_cuisine} profile refers to missing "
                    f"dish pool: {cuisine}"
                )

            if quantity > len(DISH_POOLS[cuisine]):
                raise ValueError(
                    f"{primary_cuisine} requests {quantity} "
                    f"{cuisine} dishes, but pool has "
                    f"{len(DISH_POOLS[cuisine])}"
                )


# ============================================================
# BUILD A 25-DISH MENU
# ============================================================

def build_menu(primary_cuisine):

    profile = PROFILES.get(
        primary_cuisine,
        PROFILES["Indian"],
    )

    result = []

    for cuisine, quantity in profile:

        for name in DISH_POOLS[cuisine][:quantity]:

            result.append(
                make_dish_data(name, cuisine)
            )

    if len(result) != DISHES_PER_RESTAURANT:
        raise ValueError(
            f"{primary_cuisine}: expected 25 dishes, "
            f"got {len(result)}"
        )

    names = [
        item["name"]
        for item in result
    ]

    if len(set(names)) != DISHES_PER_RESTAURANT:
        raise ValueError(
            f"Duplicate proposed dish names for {primary_cuisine}"
        )

    return result


# ============================================================
# DATA CONVERSION HELPERS
# ============================================================

def get_dish_data(dish):
    """Read every managed field from an existing Dish record."""

    return {
        field: deepcopy(
            getattr(dish, field)
        )
        for field in DISH_FIELDS
    }


def csv_value(value):
    """Convert JSON fields and other values into CSV-safe text."""

    if isinstance(value, (dict, list)):

        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
        )

    return value


def make_report_row(
    restaurant,
    dish,
    proposed,
    protected,
):

    current = get_dish_data(dish)

    # Protected dishes retain every existing attribute.
    if protected:
        future = deepcopy(current)

    else:
        future = deepcopy(proposed)

    changed_fields = [
        field
        for field in DISH_FIELDS
        if current[field] != future[field]
    ]

    row = {
        "restaurant_id": restaurant.id,
        "restaurant": restaurant.name,
        "city": restaurant.city,
        "primary_cuisine": restaurant.cuisine,
        "dish_id": dish.id,
        "protected_cart_item": protected,
    }

    for field in DISH_FIELDS:

        row[f"current_{field}"] = csv_value(
            current[field]
        )

        row[f"proposed_{field}"] = csv_value(
            future[field]
        )

    row["changed_fields"] = ", ".join(
        changed_fields
    )

    row["would_change"] = bool(
        changed_fields
    )

    return row, future


# ============================================================
# BUILD A MENU WHILE RESPECTING PROTECTED DISHES
# ============================================================

def build_protected_aware_menu(
    restaurant,
    existing,
    protected_ids,
):
    """
    Build the restaurant menu while preserving all cart-linked dishes.

    Protected dishes count toward their existing cuisine allocations.
    Only the remaining quantities are selected from the menu profile.

    This function does not modify database records.
    """

    desired = build_menu(restaurant.cuisine)

    protected = [
        dish
        for dish in existing
        if dish.id in protected_ids
    ]

    selected = []

    for dish in protected:
        selected.append({
            "protected": True,
            "data": get_dish_data(dish),
        })

    selected_names = {
        item["data"]["name"]
        for item in selected
    }

    profile = PROFILES.get(
        restaurant.cuisine,
        PROFILES["Indian"],
    )

    target_counts = dict(profile)

    # Count the existing cuisine allocation occupied by cart dishes.
    selected_counts = Counter(
        item["data"]["cuisine"]
        for item in selected
    )

    # A protected dish cannot be removed or reclassified.
    # If it exceeds a profile allocation, stop for manual review.
    for cuisine, count in selected_counts.items():

        allowed = target_counts.get(cuisine, 0)

        if count > allowed:
            raise ValueError(
                f"{restaurant.name}: protected dishes exceed "
                f"the {cuisine} allocation. "
                f"Protected={count}, expected={allowed}. "
                "Manual review required."
            )

    # Fill only the remaining quantity for each cuisine.
    for item in desired:

        if item["name"] in selected_names:
            continue

        cuisine = item["cuisine"]

        target = target_counts.get(cuisine, 0)
        current = selected_counts.get(cuisine, 0)

        if current >= target:
            continue

        selected.append({
            "protected": False,
            "data": item,
        })

        selected_names.add(item["name"])
        selected_counts[cuisine] = current + 1

    # Check the final menu size.
    if len(selected) != DISHES_PER_RESTAURANT:
        raise ValueError(
            f"{restaurant.name}: could not prepare exactly "
            f"{DISHES_PER_RESTAURANT} dishes. "
            f"Selected={len(selected)}, "
            f"Expected={DISHES_PER_RESTAURANT}"
        )

    # Check every cuisine allocation.
    for cuisine, expected_count in target_counts.items():

        actual_count = selected_counts.get(cuisine, 0)

        if actual_count != expected_count:
            raise ValueError(
                f"{restaurant.name}: incorrect {cuisine} allocation. "
                f"Expected={expected_count}, "
                f"Actual={actual_count}"
            )

    # Do not allow any unexpected cuisine.
    unexpected_cuisines = (
        set(selected_counts.keys())
        - set(target_counts.keys())
    )

    if unexpected_cuisines:
        raise ValueError(
            f"{restaurant.name}: unexpected protected cuisines: "
            f"{sorted(unexpected_cuisines)}"
        )

    return selected, protected


# ============================================================
# MAIN DRY-RUN
# ============================================================

def main():

    validate_configuration()

    db = SessionLocal()

    try:

        restaurants = (
            db.query(Restaurant)
            .order_by(
                Restaurant.city,
                Restaurant.name,
            )
            .all()
        )

        dishes = (
            db.query(Dish)
            .order_by(
                Dish.restaurant_id,
                Dish.id,
            )
            .all()
        )

        # ----------------------------------------------------
        # Catalogue size validation
        # ----------------------------------------------------

        if len(restaurants) != EXPECTED_RESTAURANTS:
            raise ValueError(
                f"Expected {EXPECTED_RESTAURANTS} restaurants, "
                f"found {len(restaurants)}"
            )

        if len(dishes) != EXPECTED_DISHES:
            raise ValueError(
                f"Expected {EXPECTED_DISHES} dishes, "
                f"found {len(dishes)}"
            )

        dishes_by_restaurant = {}

        for dish in dishes:

            dishes_by_restaurant.setdefault(
                dish.restaurant_id,
                [],
            ).append(dish)

        # ----------------------------------------------------
        # Protect every dish currently linked to a cart.
        # ----------------------------------------------------

        protected_ids = {
            row[0]
            for row in (
                db.query(CartItem.dish_id)
                .distinct()
                .all()
            )
        }

        existing_dish_ids = {
            dish.id
            for dish in dishes
        }

        missing_cart_dishes = (
            protected_ids - existing_dish_ids
        )

        if missing_cart_dishes:
            raise ValueError(
                "Cart references missing dish IDs: "
                f"{sorted(missing_cart_dishes)}"
            )

        report_rows = []

        cuisine_counts = Counter()

        protected_count = 0
        changed_count = 0

        sample_menus = []

        # ----------------------------------------------------
        # Process each restaurant
        # ----------------------------------------------------

        for restaurant in restaurants:

            existing = dishes_by_restaurant.get(
                restaurant.id,
                [],
            )

            if len(existing) != DISHES_PER_RESTAURANT:
                raise ValueError(
                    f"{restaurant.name}: expected "
                    f"{DISHES_PER_RESTAURANT} dishes, "
                    f"found {len(existing)}"
                )

            # Build a menu with protected cart dishes counted
            # against their existing cuisine allocations.
            selected, protected = build_protected_aware_menu(
                restaurant,
                existing,
                protected_ids,
            )

            protected_count += len(protected)

            # Assign proposed values only to unprotected rows.
            editable_dishes = [
                dish
                for dish in existing
                if dish.id not in protected_ids
            ]

            planned_items = [
                item
                for item in selected
                if not item["protected"]
            ]

            if len(editable_dishes) != len(planned_items):
                raise ValueError(
                    f"Dish assignment mismatch for "
                    f"{restaurant.name}"
                )

            planned_by_id = {}

            for dish, item in zip(
                editable_dishes,
                planned_items,
            ):

                planned_by_id[dish.id] = item["data"]

            restaurant_sample = []

            for dish in existing:

                is_protected = (
                    dish.id in protected_ids
                )

                proposed = (
                    None
                    if is_protected
                    else planned_by_id[dish.id]
                )

                row, future = make_report_row(
                    restaurant,
                    dish,
                    proposed,
                    is_protected,
                )

                report_rows.append(row)

                cuisine_counts[
                    future["cuisine"]
                ] += 1

                if row["would_change"]:
                    changed_count += 1

                restaurant_sample.append({
                    "name": future["name"],
                    "cuisine": future["cuisine"],
                    "price": future["price"],
                    "is_veg": future["is_veg"],
                    "protected": is_protected,
                })

            sample_menus.append({
                "restaurant": restaurant,
                "dishes": restaurant_sample,
            })

        # ----------------------------------------------------
        # Final report integrity checks
        # ----------------------------------------------------

        if len(report_rows) != EXPECTED_DISHES:
            raise ValueError(
                f"Expected {EXPECTED_DISHES} report rows, "
                f"got {len(report_rows)}"
            )

        if protected_count != len(protected_ids):
            raise ValueError(
                "Protected cart dish count does not match "
                "the number of unique cart-linked dish IDs."
            )

        unchanged_count = sum(
            1
            for row in report_rows
            if not row["would_change"]
        )

        if changed_count + unchanged_count != EXPECTED_DISHES:
            raise ValueError(
                "Report change-count validation failed"
            )

        # Confirm that every protected dish has zero changed fields.
        protected_changes = [
            row
            for row in report_rows
            if row["protected_cart_item"]
            and row["would_change"]
        ]

        if protected_changes:
            raise ValueError(
                "Protected cart dishes contain proposed changes."
            )

        # ----------------------------------------------------
        # Write CSV report only.
        # NO DATABASE WRITES OCCUR.
        # ----------------------------------------------------

        fieldnames = list(
            report_rows[0].keys()
        )

        with REPORT_FILE.open(
            "w",
            newline="",
            encoding="utf-8-sig",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
            )

            writer.writeheader()
            writer.writerows(report_rows)

        # ----------------------------------------------------
        # Console summary
        # ----------------------------------------------------

        print(
            "\n========== MENU CURATION DRY RUN V4 =========="
        )

        print("DATABASE CHANGES: NONE")
        print("Database writes: DISABLED")

        print(
            f"Restaurants checked: {len(restaurants)}"
        )

        print(
            f"Dish records checked: {len(dishes)}"
        )

        print(
            f"Cart-protected dishes: {protected_count}"
        )

        print(
            f"Records proposed for update: {changed_count}"
        )

        print(
            f"Records unchanged: {unchanged_count}"
        )

        print(
            "\n=== PROPOSED CUISINE DISTRIBUTION ==="
        )

        for cuisine, count in sorted(
            cuisine_counts.items()
        ):

            print(
                f"{cuisine}: {count}"
            )

        print(
            "\n=== SAMPLE RESTAURANT MENUS ==="
        )

        for menu in sample_menus[:5]:

            restaurant = menu["restaurant"]

            print(
                f"\n{restaurant.name} | "
                f"{restaurant.city} | "
                f"Primary cuisine: {restaurant.cuisine}"
            )

            for item in menu["dishes"]:

                marker = (
                    "[CART - PROTECTED]"
                    if item["protected"]
                    else ""
                )

                food_type = (
                    "Veg"
                    if item["is_veg"]
                    else "Non-veg"
                )

                print(
                    f"  {item['name']} | "
                    f"{item['cuisine']} | "
                    f"Rs. {item['price']} | "
                    f"{food_type} {marker}"
                )

        # ----------------------------------------------------
        # Italian restaurant validation
        # ----------------------------------------------------

        italian_restaurants = [
            menu
            for menu in sample_menus
            if menu["restaurant"].cuisine == "Italian"
        ]

        print(
            "\n=== ITALIAN RESTAURANT VALIDATION ==="
        )

        print(
            "Italian restaurants in sample display: "
            f"{len(italian_restaurants)}"
        )

        print(
            "\nCSV report:",
            REPORT_FILE.resolve()
        )

        print(
            "\nNo database records were changed."
        )

    except Exception:

        # Rollback is defensive; this script has no DB writes.
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
