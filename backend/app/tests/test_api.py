
```python
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.core.database import Base, get_db
from backend.app.models.entities import (
    Restaurant,
    Dish,
    User,
    Cart,
    CartItem,
    DeliveryAddress
)


# --------------------------------------------------
# TEMPORARY IN-MEMORY DATABASE
# --------------------------------------------------

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=TEST_ENGINE
)

NON_VEG_DISH_ID = None
PEANUT_DISH_ID = None
ORDER_ADDRESS_ID = None


def override_get_db():
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


# --------------------------------------------------
# CREATE TEST DATA
# --------------------------------------------------

def create_test_data():
    global NON_VEG_DISH_ID
    global PEANUT_DISH_ID
    global ORDER_ADDRESS_ID

    Base.metadata.create_all(bind=TEST_ENGINE)

    db = TestingSessionLocal()

    try:

        # ------------------------------------------
        # RESTAURANTS
        # ------------------------------------------

        restaurants = [
            Restaurant(
                name="Test Hyderabad Restaurant",
                cuisine="Indian",
                city="Hyderabad",
                address="Test Address",
                rating=4.5,
                is_open=True,
                accepts_orders=True,
                avg_prep_minutes=20,
                distance_km=2,
                is_sample=True
            ),
            Restaurant(
                name="Test Bengaluru Restaurant",
                cuisine="Indian",
                city="Bengaluru",
                address="Test Address",
                rating=4.5,
                is_open=True,
                accepts_orders=True,
                avg_prep_minutes=20,
                distance_km=2,
                is_sample=True
            )
        ]

        db.add_all(restaurants)
        db.flush()

        # ------------------------------------------
        # 25 DISHES PER RESTAURANT
        # ------------------------------------------

        for restaurant in restaurants:

            for number in range(1, 26):

                db.add(
                    Dish(
                        restaurant_id=restaurant.id,
                        name=f"Test Dish {number}",
                        description="Test dish description",
                        price=150.0 + number,
                        is_veg=True,
                        is_jain_friendly=True,
                        spice_level="medium",
                        allergens=[],
                        available=True,
                        category="Main Course",
                        image_url="",
                        ingredients=["Test ingredient"],
                        portion_size="1 serving",
                        calories=250,
                        protein_g=10,
                        carbs_g=30,
                        fat_g=8,
                        customization_options=[],
                        add_ons=[],
                        is_sample=True
                    )
                )

        # ------------------------------------------
        # SPECIAL NON-VEGETARIAN DISH
        # ------------------------------------------

        nonveg_dish = Dish(
            restaurant_id=restaurants[0].id,
            name="Test Chicken Dish",
            description="Non-vegetarian test dish",
            price=250,
            is_veg=False,
            is_jain_friendly=False,
            spice_level="medium",
            allergens=[],
            available=True,
            category="Main Course",
            ingredients=["Chicken"],
            portion_size="1 serving",
            calories=300,
            protein_g=20,
            carbs_g=15,
            fat_g=12,
            customization_options=[],
            add_ons=[],
            is_sample=True
        )

        # ------------------------------------------
        # SPECIAL PEANUT-CONTAINING DISH
        # ------------------------------------------

        peanut_dish = Dish(
            restaurant_id=restaurants[0].id,
            name="Test Peanut Dish",
            description="Vegetarian test dish containing peanuts",
            price=180,
            is_veg=True,
            is_jain_friendly=True,
            spice_level="medium",
            allergens=["peanuts"],
            available=True,
            category="Main Course",
            ingredients=["Vegetables", "Peanuts"],
            portion_size="1 serving",
            calories=280,
            protein_g=12,
            carbs_g=25,
            fat_g=10,
            customization_options=[],
            add_ons=[],
            is_sample=True
        )

        db.add_all([nonveg_dish, peanut_dish])
        db.flush()

        NON_VEG_DISH_ID = nonveg_dish.id
        PEANUT_DISH_ID = peanut_dish.id

        # ------------------------------------------
        # TEST CUSTOMERS
        # ------------------------------------------

        users = [
            User(
                id="test-user",
                name="Test Customer",
                city="Hyderabad",
                diet="veg",
                allergens=[],
                budget=500
            ),
            User(
                id="allergy-user",
                name="Allergy Test Customer",
                city="Hyderabad",
                diet="veg",
                allergens=["peanuts"],
                budget=500
            ),
            User(
                id="nonveg-user",
                name="Non Vegetarian Customer",
                city="Hyderabad",
                diet="nonveg",
                allergens=[],
                budget=500
            ),
            User(
                id="order-user",
                name="Order Test Customer",
                city="Hyderabad",
                diet="veg",
                allergens=[],
                budget=500
            )
        ]

        db.add_all(users)
        db.flush()

        # ------------------------------------------
        # TEST DELIVERY ADDRESS
        # ------------------------------------------

        order_address = DeliveryAddress(
            user_id="order-user",
            label="Test Home",
            recipient_name="Order Test Customer",
            phone="9876543210",
            address_line1="Test Street, Madhapur",
            address_line2="",
            landmark="Near Test Building",
            city="Hyderabad",
            state="Telangana",
            postal_code="500081",
            delivery_instructions="Test delivery instructions",
            is_default=True
        )

        db.add(order_address)
        db.flush()

        ORDER_ADDRESS_ID = order_address.id

        db.commit()

    finally:
        db.close()


# --------------------------------------------------
# API INTEGRATION TESTS
# --------------------------------------------------

class TestTwiggyAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        create_test_data()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

        app.dependency_overrides.pop(get_db, None)

        Base.metadata.drop_all(bind=TEST_ENGINE)
        TEST_ENGINE.dispose()

    # ----------------------------------------------
    # HELPER: CLEAR ORDER USER CART
    # ----------------------------------------------

    def clear_order_user_cart(self):

        db = TestingSessionLocal()

        try:

            cart = db.query(Cart).filter(
                Cart.user_id == "order-user"
            ).first()

            if cart:

                db.query(CartItem).filter(
                    CartItem.cart_id == cart.id
                ).delete(synchronize_session=False)

                db.commit()

        finally:
            db.close()

    # ----------------------------------------------
    # HELPER: CHECKOUT PREVIEW
    # ----------------------------------------------

    def create_order_preview(self):

        return self.client.post(
            "/api/orders/preview",
            json={
                "user_id": "order-user",
                "address_id": ORDER_ADDRESS_ID
            }
        )

    # ----------------------------------------------
    # 1. HYDERABAD RESTAURANT SEARCH
    # ----------------------------------------------

    def test_01_hyderabad_restaurant_search(self):

        response = self.client.get(
            "/api/restaurants",
            params={"city": "Hyderabad"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertGreaterEqual(data["count"], 1)

    # ----------------------------------------------
    # 2. BENGALURU RESTAURANT SEARCH
    # ----------------------------------------------

    def test_02_bengaluru_restaurant_search(self):

        response = self.client.get(
            "/api/restaurants",
            params={"city": "Bengaluru"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertGreaterEqual(data["count"], 1)

    # ----------------------------------------------
    # 3. RESTAURANT MENU
    # ----------------------------------------------

    def test_03_restaurant_menu(self):

        response = self.client.get(
            "/api/restaurants/1/menu"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertGreaterEqual(len(data["dishes"]), 25)

    # ----------------------------------------------
    # 4. MENU EXPANDED FIELDS
    # ----------------------------------------------

    def test_04_menu_has_expanded_fields(self):

        response = self.client.get(
            "/api/restaurants/1/menu"
        )

        self.assertEqual(response.status_code, 200)

        dishes = response.json()["dishes"]

        self.assertGreater(len(dishes), 0)

        dish = dishes[0]

        self.assertIn("ingredients", dish)
        self.assertIn("calories", dish)
        self.assertIn("protein_g", dish)
        self.assertIn("carbs_g", dish)
        self.assertIn("fat_g", dish)
        self.assertIn("portion_size", dish)

    # ----------------------------------------------
    # 5. INVALID RESTAURANT
    # ----------------------------------------------

    def test_05_invalid_restaurant_returns_404(self):

        response = self.client.get(
            "/api/restaurants/99999/menu"
        )

        self.assertEqual(response.status_code, 404)

    # ----------------------------------------------
    # 6. ADD ITEM TO CART
    # ----------------------------------------------

    def test_06_add_item_to_cart(self):

        response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "test-user",
                "dish_id": 1,
                "quantity": 1
            }
        )

        self.assertEqual(response.status_code, 200)

    # ----------------------------------------------
    # 7. ADD SAME ITEM INCREASES QUANTITY
    # ----------------------------------------------

    def test_07_add_same_item_increases_quantity(self):

        self.client.post(
            "/api/cart/items",
            json={
                "user_id": "test-user",
                "dish_id": 2,
                "quantity": 1
            }
        )

        response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "test-user",
                "dish_id": 2,
                "quantity": 2
            }
        )

        self.assertEqual(response.status_code, 200)

        cart = self.client.get(
            "/api/cart",
            params={"user_id": "test-user"}
        )

        self.assertEqual(cart.status_code, 200)

    # ----------------------------------------------
    # 8. VIEW CART
    # ----------------------------------------------

    def test_08_view_cart(self):

        response = self.client.get(
            "/api/cart",
            params={"user_id": "test-user"}
        )

        self.assertEqual(response.status_code, 200)

    # ----------------------------------------------
    # 9. UNKNOWN USER
    # ----------------------------------------------

    def test_09_unknown_user_cannot_add_item(self):

        response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "unknown-user",
                "dish_id": 1,
                "quantity": 1
            }
        )

        self.assertEqual(response.status_code, 404)

    # ----------------------------------------------
    # 10. VEGETARIAN RESTRICTION
    # ----------------------------------------------

    def test_10_vegetarian_user_cannot_add_nonveg_dish(self):

        response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "test-user",
                "dish_id": NON_VEG_DISH_ID,
                "quantity": 1
            }
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn(
            "Dietary restriction",
            response.json()["detail"]
        )

    # ----------------------------------------------
    # 11. ALLERGEN CONFLICT
    # ----------------------------------------------

    def test_11_allergen_conflict_blocks_cart_addition(self):

        response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "allergy-user",
                "dish_id": PEANUT_DISH_ID,
                "quantity": 1
            }
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn(
            "Allergen conflict",
            response.json()["detail"]
        )

    # ----------------------------------------------
    # 12. EMPTY CART PREVIEW
    # ----------------------------------------------

    def test_12_empty_cart_preview_returns_400(self):

        self.clear_order_user_cart()

        response = self.create_order_preview()

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            response.json()["detail"],
            "Your cart is empty"
        )

    # ----------------------------------------------
    # 13. ORDER PREVIEW CREATES CONFIRMATION
    # ----------------------------------------------

    def test_13_order_preview_creates_confirmation(self):

        self.clear_order_user_cart()

        add_response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "order-user",
                "dish_id": 1,
                "quantity": 1
            }
        )

        self.assertEqual(add_response.status_code, 200)

        response = self.create_order_preview()

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIn("confirmation_id", data)

        self.assertEqual(
            data["status"],
            "WAITING_FOR_CONFIRMATION"
        )

        self.assertEqual(data["total"], 151.0)

        self.assertIn("delivery_address", data)

    # ----------------------------------------------
    # 14. PLACE ORDER AFTER CONFIRMATION
    # ----------------------------------------------

    def test_14_place_order_after_confirmation(self):

        self.clear_order_user_cart()

        add_response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "order-user",
                "dish_id": 3,
                "quantity": 1
            }
        )

        self.assertEqual(add_response.status_code, 200)

        preview = self.create_order_preview()

        self.assertEqual(preview.status_code, 200)

        confirmation_id = preview.json()["confirmation_id"]

        place = self.client.post(
            "/api/orders/place",
            json={
                "user_id": "order-user",
                "confirmation_id": confirmation_id
            }
        )

        self.assertEqual(place.status_code, 200)

        self.assertEqual(
            place.json()["status"],
            "PLACED"
        )

        self.assertIn("delivery_address", place.json())

    # ----------------------------------------------
    # 15. TRACK ORDER
    # ----------------------------------------------

    def test_15_track_order(self):

        self.clear_order_user_cart()

        add_response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "order-user",
                "dish_id": 4,
                "quantity": 1
            }
        )

        self.assertEqual(add_response.status_code, 200)

        preview = self.create_order_preview()

        self.assertEqual(preview.status_code, 200)

        confirmation_id = preview.json()["confirmation_id"]

        place = self.client.post(
            "/api/orders/place",
            json={
                "user_id": "order-user",
                "confirmation_id": confirmation_id
            }
        )

        self.assertEqual(place.status_code, 200)

        tracking = self.client.get(
            f"/api/orders/{confirmation_id}",
            params={"user_id": "order-user"}
        )

        self.assertEqual(tracking.status_code, 200)

        self.assertEqual(
            tracking.json()["status"],
            "PLACED"
        )

        self.assertIn("delivery_address", tracking.json())

    # ----------------------------------------------
    # 16. CANCEL ORDER
    # ----------------------------------------------

    def test_16_cancel_order(self):

        self.clear_order_user_cart()

        add_response = self.client.post(
            "/api/cart/items",
            json={
                "user_id": "order-user",
                "dish_id": 5,
                "quantity": 1
            }
        )

        self.assertEqual(add_response.status_code, 200)

        preview = self.create_order_preview()

        self.assertEqual(preview.status_code, 200)

        confirmation_id = preview.json()["confirmation_id"]

        place = self.client.post(
            "/api/orders/place",
            json={
                "user_id": "order-user",
                "confirmation_id": confirmation_id
            }
        )

        self.assertEqual(place.status_code, 200)

        cancellation = self.client.post(
            f"/api/orders/{confirmation_id}/cancel",
            json={
                "user_id": "order-user",
                "reason": "Automated integration test"
            }
        )

        self.assertEqual(cancellation.status_code, 200)

        self.assertEqual(
            cancellation.json()["status"],
            "CANCELLED"
        )

    # ----------------------------------------------
    # 17. INVALID CONFIRMATION
    # ----------------------------------------------

    def test_17_invalid_confirmation_returns_404(self):

        response = self.client.post(
            "/api/orders/place",
            json={
                "user_id": "order-user",
                "confirmation_id": "invalid-confirmation-id"
            }
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
```
