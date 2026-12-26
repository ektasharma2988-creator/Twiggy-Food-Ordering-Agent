
from backend.app.core.database import SessionLocal
from backend.app.models.entities import (
    User,
    Restaurant,
    Dish
)


def seed_data():
    db = SessionLocal()

    try:
        # Create a demo user only if it does not exist.
        user = db.query(User).filter(
            User.id == "demo-user"
        ).first()

        if not user:
            db.add(
                User(
                    id="demo-user",
                    name="Demo Customer",
                    city="Hyderabad",
                    diet="veg",
                    allergens=["peanuts"],
                    budget=500
                )
            )

        # Do not insert duplicate sample data.
        if db.query(Restaurant).count() > 0:
            db.commit()
            return

        restaurants = [
            Restaurant(
                name="Spice Garden",
                cuisine="Indian",
                city="Hyderabad",
                address="Madhapur, Hyderabad",
                rating=4.8,
                is_open=True,
                accepts_orders=True,
                avg_prep_minutes=20,
                distance_km=2,
                description="Indian vegetarian and non-vegetarian food."
            ),
            Restaurant(
                name="Pizza Palace",
                cuisine="Italian",
                city="Hyderabad",
                address="Kondapur, Hyderabad",
                rating=4.5,
                is_open=True,
                accepts_orders=True,
                avg_prep_minutes=25,
                distance_km=3,
                description="Fresh pizzas and Italian food."
            ),
            Restaurant(
                name="Green Bowl",
                cuisine="Healthy",
                city="Hyderabad",
                address="Gachibowli, Hyderabad",
                rating=4.7,
                is_open=True,
                accepts_orders=True,
                avg_prep_minutes=15,
                distance_km=1.5,
                description="Healthy vegetarian meals."
            ),
            Restaurant(
                name="Royal Biryani",
                cuisine="Indian",
                city="Hyderabad",
                address="Kukatpally, Hyderabad",
                rating=4.6,
                is_open=True,
                accepts_orders=True,
                avg_prep_minutes=30,
                distance_km=4,
                description="Traditional biryani and Indian meals."
            ),
            Restaurant(
                name="Dessert House",
                cuisine="Desserts",
                city="Hyderabad",
                address="Jubilee Hills, Hyderabad",
                rating=4.4,
                is_open=False,
                accepts_orders=False,
                avg_prep_minutes=15,
                distance_km=5,
                description="Cakes, ice creams and desserts."
            )
        ]

        db.add_all(restaurants)
        db.flush()

        dishes = [
            Dish(
                restaurant_id=1,
                name="Paneer Tikka",
                description="Spicy grilled paneer.",
                price=220,
                is_veg=True,
                is_jain_friendly=False,
                spice_level="high",
                allergens=["dairy"],
                prep_time_minutes=20
            ),
            Dish(
                restaurant_id=1,
                name="Dal Tadka",
                description="Yellow lentils with spices.",
                price=160,
                is_veg=True,
                is_jain_friendly=False,
                spice_level="medium",
                allergens=[],
                prep_time_minutes=15
            ),
            Dish(
                restaurant_id=1,
                name="Chicken Curry",
                description="Traditional chicken curry.",
                price=280,
                is_veg=False,
                spice_level="high",
                allergens=[],
                prep_time_minutes=25
            ),
            Dish(
                restaurant_id=2,
                name="Margherita Pizza",
                description="Classic cheese pizza.",
                price=250,
                is_veg=True,
                spice_level="low",
                allergens=["dairy", "gluten"],
                prep_time_minutes=20
            ),
            Dish(
                restaurant_id=2,
                name="Farmhouse Pizza",
                description="Vegetable loaded pizza.",
                price=290,
                is_veg=True,
                spice_level="medium",
                allergens=["dairy", "gluten"],
                prep_time_minutes=25
            ),
            Dish(
                restaurant_id=2,
                name="Chicken Pizza",
                description="Pizza topped with chicken.",
                price=320,
                is_veg=False,
                spice_level="medium",
                allergens=["dairy", "gluten"],
                prep_time_minutes=25
            ),
            Dish(
                restaurant_id=3,
                name="Veg Salad Bowl",
                description="Fresh vegetables and greens.",
                price=180,
                is_veg=True,
                is_jain_friendly=True,
                spice_level="low",
                allergens=[],
                prep_time_minutes=10
            ),
            Dish(
                restaurant_id=3,
                name="Paneer Rice Bowl",
                description="Rice with grilled paneer.",
                price=240,
                is_veg=True,
                spice_level="medium",
                allergens=["dairy"],
                prep_time_minutes=15
            ),
            Dish(
                restaurant_id=3,
                name="Fruit Bowl",
                description="Seasonal fresh fruits.",
                price=150,
                is_veg=True,
                is_jain_friendly=True,
                spice_level="low",
                allergens=[],
                prep_time_minutes=5
            ),
            Dish(
                restaurant_id=4,
                name="Veg Biryani",
                description="Vegetable biryani with spices.",
                price=190,
                is_veg=True,
                spice_level="high",
                allergens=[],
                prep_time_minutes=25
            ),
            Dish(
                restaurant_id=4,
                name="Chicken Biryani",
                description="Hyderabadi chicken biryani.",
                price=280,
                is_veg=False,
                spice_level="high",
                allergens=[],
                prep_time_minutes=30
            ),
            Dish(
                restaurant_id=4,
                name="Paneer Biryani",
                description="Paneer biryani.",
                price=230,
                is_veg=True,
                spice_level="medium",
                allergens=["dairy"],
                prep_time_minutes=25
            ),
            Dish(
                restaurant_id=5,
                name="Chocolate Cake",
                description="Chocolate layered cake.",
                price=180,
                is_veg=True,
                spice_level="low",
                allergens=["dairy", "gluten", "eggs"],
                prep_time_minutes=10
            ),
            Dish(
                restaurant_id=5,
                name="Vanilla Ice Cream",
                description="Classic vanilla ice cream.",
                price=120,
                is_veg=True,
                spice_level="low",
                allergens=["dairy"],
                prep_time_minutes=5
            ),
            Dish(
                restaurant_id=5,
                name="Brownie",
                description="Chocolate brownie.",
                price=160,
                is_veg=True,
                spice_level="low",
                allergens=["dairy", "gluten", "eggs"],
                prep_time_minutes=10
            )
        ]

        db.add_all(dishes)
        db.commit()

        print("Twiggy sample database created successfully!")
        print("5 restaurants and 15 dishes inserted.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
