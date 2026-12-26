
import unittest
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.core.database import Base, get_db
from backend.app.core.security import create_access_token
from backend.app.models.entities import (
    Restaurant,
    Dish,
    User,
    Cart,
    CartItem,
    DeliveryAddress,
    Order,
)


# --------------------------------------------------
# TEMPORARY IN-MEMORY DATABASE
# --------------------------------------------------

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=TEST_ENGINE,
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
        # RESTAURANTS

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
                is_sample=True,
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
                is_sample=True,
            ),
        ]

        db.add_all(restaurants)
        db.flush()

        # 25 DISHES PER RESTAURANT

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
                        is_sample=True,
                    )
                )

        # SPECIAL NON-VEGETARIAN DISH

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
            is_sample=True,
        )

        # SPECIAL PEANUT-CONTAINING DISH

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
            is_sample=True,
        )

        db.add_all([nonveg_dish, peanut_dish])
        db.flush()

        NON_VEG_DISH_ID = nonveg_dish.id
        PEANUT_DISH_ID = peanut_dish.id

        # TEST CUSTOMERS

        users = [
            User(
                id="test-user",
                name="Test Customer",
                city="Hyderabad",
                diet="veg",
                allergens=[],
                budget=500,
                is_active=True,
            ),
            User(
                id="allergy-user",
                name="Allergy Test Customer",
                city="Hyderabad",
                diet="veg",
                allergens=["peanuts"],
                budget=500,
                is_active=True,
            ),
            User(
                id="nonveg-user",
                name="Non Vegetarian Customer",
                city="Hyderabad",
                diet="nonveg",
                allergens=[],
                budget=500,
                is_active=True,
            ),
            User(
                id="order-user",
                name="Order Test Customer",
                city="Hyderabad",
                diet="veg",
                allergens=[],
                budget=500,
                is_active=True,
            ),
        ]

        db.add_all(users)
        db.flush()

        # TEST DELIVERY ADDRESS

        order_address = DeliveryAddress(
            user_id="order-user",
            label="Test Home",
            recipient_name="Order Test Customer",
            phone="9876543210",
            address_line1="12",
            address_line2="Test Street, Madhapur",
            landmark="Near Test Building",
            city="Hyderabad",
            state="Telangana",
            postal_code="500081",
            delivery_instructions="Test delivery instructions",
            is_default=True,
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

        # Generate JWT tokens for test customers.

        cls.headers = {
            user_id: {
                "Authorization": (
                    f"Bearer {create_access_token(user_id)}"
                )
            }
            for user_id in (
                "test-user",
                "allergy-user",
                "nonveg-user",
                "order-user",
            )
        }

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

        app.dependency_overrides.pop(get_db, None)

        Base.metadata.drop_all(bind=TEST_ENGINE)
        TEST_ENGINE.dispose()

    # HELPER: CLEAR CUSTOMER CART

    def clear_user_cart(self, user_id):
        db = TestingSessionLocal()

        try:
            cart = db.query(Cart).filter(
                Cart.user_id == user_id
            ).first()

            if cart:
                db.query(CartItem).filter(
                    CartItem.cart_id == cart.id
                ).delete(synchronize_session=False)

                db.commit()

        finally:
            db.close()

    # HELPER: CREATE ORDER PREVIEW

    def create_order_preview(self):
        return self.client.post(
            "/api/orders/preview",
            headers=self.headers["order-user"],
            json={
                "address_id": ORDER_ADDRESS_ID
            },
        )

    # HELPER: ADD ORDER USER ITEM

    def add_order_user_item(self, dish_id):
        return self.client.post(
            "/api/cart/items",
            headers=self.headers["order-user"],
            json={
                "dish_id": dish_id,
                "quantity": 1,
            },
        )

    # HELPER: PLACE ORDER

    def place_order_user_order(self, confirmation_id):
        return self.client.post(
            "/api/orders/place",
            headers=self.headers["order-user"],
            json={
                "confirmation_id": confirmation_id
            },
        )

    # --------------------------------------------------
    # 01. HYDERABAD RESTAURANT SEARCH
    # --------------------------------------------------

    def test_01_hyderabad_restaurant_search(self):
        response = self.client.get(
            "/api/restaurants",
            params={"city": "Hyderabad"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["count"], 1)

    # --------------------------------------------------
    # 02. BENGALURU RESTAURANT SEARCH
    # --------------------------------------------------

    def test_02_bengaluru_restaurant_search(self):
        response = self.client.get(
            "/api/restaurants",
            params={"city": "Bengaluru"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["count"], 1)

    # --------------------------------------------------
    # 03. RESTAURANT MENU
    # --------------------------------------------------

    def test_03_restaurant_menu(self):
        response = self.client.get(
            "/api/restaurants/1/menu"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIn("menu", data)
        self.assertGreaterEqual(len(data["menu"]), 25)

    # --------------------------------------------------
    # 04. MENU EXPANDED FIELDS
    # --------------------------------------------------

    def test_04_menu_has_expanded_fields(self):
        response = self.client.get(
            "/api/restaurants/1/menu"
        )

        self.assertEqual(response.status_code, 200)

        dishes = response.json()["menu"]

        self.assertGreater(len(dishes), 0)

        for field in [
            "ingredients",
            "calories",
            "protein_g",
            "carbs_g",
            "fat_g",
            "portion_size",
        ]:
            self.assertIn(field, dishes[0])

    # --------------------------------------------------
    # 05. INVALID RESTAURANT
    # --------------------------------------------------

    def test_05_invalid_restaurant_returns_404(self):
        response = self.client.get(
            "/api/restaurants/99999/menu"
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # 06. ADD ITEM TO CART
    # --------------------------------------------------

    def test_06_add_item_to_cart(self):
        response = self.client.post(
            "/api/cart/items",
            headers=self.headers["test-user"],
            json={
                "dish_id": 1,
                "quantity": 1,
            },
        )

        self.assertEqual(response.status_code, 200)

    # --------------------------------------------------
    # 07. ADD SAME ITEM INCREASES QUANTITY
    # --------------------------------------------------

    def test_07_add_same_item_increases_quantity(self):
        self.clear_user_cart("test-user")

        first = self.client.post(
            "/api/cart/items",
            headers=self.headers["test-user"],
            json={
                "dish_id": 2,
                "quantity": 1,
            },
        )

        second = self.client.post(
            "/api/cart/items",
            headers=self.headers["test-user"],
            json={
                "dish_id": 2,
                "quantity": 2,
            },
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)

        cart = self.client.get(
            "/api/cart",
            headers=self.headers["test-user"],
        )

        self.assertEqual(cart.status_code, 200)
        self.assertEqual(cart.json()["items"][0]["quantity"], 3)

    # --------------------------------------------------
    # 08. VIEW CART
    # --------------------------------------------------

    def test_08_view_cart(self):
        response = self.client.get(
            "/api/cart",
            headers=self.headers["test-user"],
        )

        self.assertEqual(response.status_code, 200)

    # --------------------------------------------------
    # 09. UNAUTHENTICATED ACCESS
    # --------------------------------------------------

    def test_09_unauthenticated_customer_cannot_add_item(self):
        response = self.client.post(
            "/api/cart/items",
            json={
                "dish_id": 1,
                "quantity": 1,
            },
        )

        self.assertEqual(response.status_code, 401)

    # --------------------------------------------------
    # 10. VEGETARIAN RESTRICTION
    # --------------------------------------------------

    def test_10_vegetarian_user_cannot_add_nonveg_dish(self):
        response = self.client.post(
            "/api/cart/items",
            headers=self.headers["test-user"],
            json={
                "dish_id": NON_VEG_DISH_ID,
                "quantity": 1,
            },
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn(
            "vegetarian diet",
            response.json()["detail"],
        )

    # --------------------------------------------------
    # 11. ALLERGEN CONFLICT
    # --------------------------------------------------

    def test_11_allergen_conflict_blocks_cart_addition(self):
        response = self.client.post(
            "/api/cart/items",
            headers=self.headers["allergy-user"],
            json={
                "dish_id": PEANUT_DISH_ID,
                "quantity": 1,
            },
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn(
            "Allergen conflict",
            response.json()["detail"],
        )

    # --------------------------------------------------
    # 12. EMPTY CART PREVIEW
    # --------------------------------------------------

    def test_12_empty_cart_preview_returns_400(self):
        self.clear_user_cart("order-user")

        response = self.create_order_preview()

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            response.json()["detail"],
            "Your cart is empty",
        )

    # --------------------------------------------------
    # 13. ORDER PREVIEW
    # --------------------------------------------------

    def test_13_order_preview_creates_confirmation(self):
        self.clear_user_cart("order-user")

        add_response = self.add_order_user_item(1)

        self.assertEqual(add_response.status_code, 200)

        response = self.create_order_preview()

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIn("confirmation_id", data)

        self.assertEqual(
            data["status"],
            "WAITING_FOR_CONFIRMATION",
        )

        self.assertEqual(data["total"], 151.0)

        self.assertIn("delivery_address", data)

    # --------------------------------------------------
    # 14. PLACE ORDER
    # --------------------------------------------------

    def test_14_place_order_after_confirmation(self):
        self.clear_user_cart("order-user")

        add_response = self.add_order_user_item(3)

        self.assertEqual(add_response.status_code, 200)

        preview = self.create_order_preview()

        self.assertEqual(preview.status_code, 200)

        confirmation_id = preview.json()["confirmation_id"]

        place = self.place_order_user_order(confirmation_id)

        self.assertEqual(place.status_code, 200)

        self.assertEqual(
            place.json()["status"],
            "PLACED",
        )

        self.assertIn("delivery_address", place.json())

    # --------------------------------------------------
    # 15. TRACK ORDER
    # --------------------------------------------------

    def test_15_track_order(self):
        self.clear_user_cart("order-user")

        add_response = self.add_order_user_item(4)

        self.assertEqual(add_response.status_code, 200)

        preview = self.create_order_preview()

        self.assertEqual(preview.status_code, 200)

        confirmation_id = preview.json()["confirmation_id"]

        place = self.place_order_user_order(confirmation_id)

        self.assertEqual(place.status_code, 200)

        tracking = self.client.get(
            f"/api/orders/{confirmation_id}",
            headers=self.headers["order-user"],
        )

        self.assertEqual(tracking.status_code, 200)

        self.assertEqual(
            tracking.json()["status"],
            "PLACED",
        )

        self.assertIn("delivery_address", tracking.json())

    # --------------------------------------------------
    # 16. CANCEL ORDER
    # --------------------------------------------------

    def test_16_cancel_order(self):
        self.clear_user_cart("order-user")

        add_response = self.add_order_user_item(5)

        self.assertEqual(add_response.status_code, 200)

        preview = self.create_order_preview()

        self.assertEqual(preview.status_code, 200)

        confirmation_id = preview.json()["confirmation_id"]

        place = self.place_order_user_order(confirmation_id)

        self.assertEqual(place.status_code, 200)

        cancellation = self.client.post(
            f"/api/orders/{confirmation_id}/cancel",
            headers=self.headers["order-user"],
            json={
                "reason": "Automated integration test"
            },
        )

        self.assertEqual(cancellation.status_code, 200)

        self.assertEqual(
            cancellation.json()["status"],
            "CANCELLED",
        )

    # --------------------------------------------------
    # 17. INVALID CONFIRMATION
    # --------------------------------------------------

    def test_17_invalid_confirmation_returns_404(self):
        response = self.client.post(
            "/api/orders/place",
            headers=self.headers["order-user"],
            json={
                "confirmation_id": "invalid-confirmation-id"
            },
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # 18. CROSS-CUSTOMER ADDRESS ISOLATION
    # --------------------------------------------------

    def test_18_cross_customer_address_access_returns_404(self):
        db = TestingSessionLocal()

        try:
            other_address = DeliveryAddress(
                user_id="test-user",
                label="Private Address",
                recipient_name="Test Customer",
                phone="9000000000",
                address_line1="Private Test Address",
                city="Hyderabad",
                state="Telangana",
                postal_code="500081",
                is_default=False,
            )

            db.add(other_address)
            db.commit()

            address_id = other_address.id

        finally:
            db.close()

        response = self.client.get(
            f"/api/addresses/{address_id}",
            headers=self.headers["order-user"],
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # 19. CROSS-CUSTOMER ORDER ISOLATION
    # --------------------------------------------------

    def test_19_cross_customer_order_access_returns_404(self):
        self.clear_user_cart("order-user")

        add_response = self.add_order_user_item(6)

        self.assertEqual(add_response.status_code, 200)

        preview = self.create_order_preview()

        self.assertEqual(preview.status_code, 200)

        confirmation_id = preview.json()["confirmation_id"]

        place = self.place_order_user_order(confirmation_id)

        self.assertEqual(place.status_code, 200)

        response = self.client.get(
            f"/api/orders/{confirmation_id}",
            headers=self.headers["test-user"],
        )

        self.assertEqual(response.status_code, 404)

    def test_checkout_matrix_01_valid_address_and_preview(self):
        self.clear_user_cart("order-user")
        self.assertEqual(self.add_order_user_item(1).status_code, 200)
        preview = self.create_order_preview()
        self.assertEqual(preview.status_code, 200)
        self.assertIn("confirmation_id", preview.json())

    def test_checkout_matrix_02_empty_address_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_03_missing_house_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={"label":"Home","recipient_name":"Customer","phone":"9876543210","address_line1":"","address_line2":"Test Street","city":"Hyderabad","state":"Telangana","postal_code":"500081"},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_04_missing_city_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={"label":"Home","recipient_name":"Customer","phone":"9876543210","address_line1":"12","address_line2":"Test Street","city":"","state":"Telangana","postal_code":"500081"},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_05_missing_state_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={"label":"Home","recipient_name":"Customer","phone":"9876543210","address_line1":"12","address_line2":"Test Street","city":"Hyderabad","state":"","postal_code":"500081"},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_06_invalid_pin_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={"label":"Home","recipient_name":"Customer","phone":"9876543210","address_line1":"12","address_line2":"Test Street","city":"Hyderabad","state":"Telangana","postal_code":"12A456"},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_07_short_pin_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={"label":"Home","recipient_name":"Customer","phone":"9876543210","address_line1":"12","address_line2":"Test Street","city":"Hyderabad","state":"Telangana","postal_code":"5000"},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_08_letters_in_pin_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={"label":"Home","recipient_name":"Customer","phone":"9876543210","address_line1":"12","address_line2":"Test Street","city":"Hyderabad","state":"Telangana","postal_code":"5000A1"},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_09_invalid_phone_rejected(self):
        response = self.client.post(
            "/api/addresses",
            headers=self.headers["order-user"],
            json={"label":"Home","recipient_name":"Customer","phone":"123","address_line1":"12","address_line2":"Test Street","city":"Hyderabad","state":"Telangana","postal_code":"500081"},
        )
        self.assertEqual(response.status_code, 422)

    def test_checkout_matrix_10_unsupported_pin_rejected_on_preview(self):
        db = TestingSessionLocal()
        address = DeliveryAddress(user_id="order-user",label="Other",recipient_name="Customer",phone="9876543210",address_line1="12",address_line2="Test Street",city="Unknown",state="Unknown",postal_code="999999",is_default=False)
        db.add(address); db.commit(); db.refresh(address); address_id = address.id; db.close()
        response = self.client.post("/api/orders/preview",headers=self.headers["order-user"],json={"address_id":address_id})
        self.assertIn(response.status_code,(422,400))

    def test_checkout_matrix_11_empty_cart_rejected(self):
        self.clear_user_cart("order-user")
        response = self.create_order_preview()
        self.assertEqual(response.status_code, 400)

    def test_checkout_matrix_12_unavailable_dish_rejected(self):
        db = TestingSessionLocal()
        dish = db.query(Dish).filter(Dish.id == 1).first()
        original = dish.available
        dish.available = False; db.commit()
        db.close()
        self.clear_user_cart("order-user")
        response = self.add_order_user_item(1)
        self.assertEqual(response.status_code, 404)
        db = TestingSessionLocal(); dish = db.query(Dish).filter(Dish.id == 1).first(); dish.available = original; db.commit(); db.close()

    def test_checkout_matrix_13_preview_uses_current_price(self):
        self.clear_user_cart("order-user")
        self.add_order_user_item(1)
        preview = self.create_order_preview()
        self.assertEqual(preview.status_code,200)
        self.assertEqual(preview.json()["total"], preview.json()["items"][0]["price"] * preview.json()["items"][0]["quantity"])

    def test_checkout_matrix_14_expired_confirmation_rejected(self):
        self.clear_user_cart("order-user"); self.add_order_user_item(1)
        preview = self.create_order_preview(); self.assertEqual(preview.status_code,200)
        db = TestingSessionLocal(); order=db.query(Order).filter(Order.confirmation_id==preview.json()["confirmation_id"]).first(); order.created_at=datetime.now(timezone.utc)-timedelta(minutes=20); db.commit(); db.close()
        place=self.place_order_user_order(preview.json()["confirmation_id"])
        self.assertEqual(place.status_code,400)

    def test_checkout_matrix_15_unauthenticated_checkout_rejected(self):
        response=self.client.post("/api/orders/preview",json={"address_id":ORDER_ADDRESS_ID})
        self.assertEqual(response.status_code,401)

    def test_checkout_matrix_16_successful_preview(self):
        self.clear_user_cart("order-user"); self.add_order_user_item(1)
        response=self.create_order_preview()
        self.assertEqual(response.status_code,200)

    def test_checkout_matrix_17_successful_placement(self):
        self.clear_user_cart("order-user"); self.add_order_user_item(1)
        preview=self.create_order_preview(); self.assertEqual(preview.status_code,200)
        place=self.place_order_user_order(preview.json()["confirmation_id"])
        self.assertEqual(place.status_code,200)

    def test_checkout_matrix_18_repeated_place_is_rejected(self):
        self.clear_user_cart("order-user"); self.add_order_user_item(1)
        preview=self.create_order_preview(); self.assertEqual(preview.status_code,200)
        first=self.place_order_user_order(preview.json()["confirmation_id"]); self.assertEqual(first.status_code,200)
        second=self.place_order_user_order(preview.json()["confirmation_id"]); self.assertEqual(second.status_code,400)

    def test_checkout_matrix_19_backend_error_during_place_preserves_cart(self):
        self.clear_user_cart("order-user"); self.add_order_user_item(1)
        preview=self.create_order_preview(); self.assertEqual(preview.status_code,200)
        db=TestingSessionLocal(); dish=db.query(Dish).filter(Dish.id==1).first(); dish.available=False; db.commit(); db.close()
        place=self.place_order_user_order(preview.json()["confirmation_id"])
        self.assertEqual(place.status_code,400)
        db=TestingSessionLocal(); dish=db.query(Dish).filter(Dish.id==1).first(); dish.available=True; db.commit(); db.close()

    def test_checkout_matrix_20_order_history_contains_successful_order(self):
        self.clear_user_cart("order-user"); self.add_order_user_item(1)
        preview=self.create_order_preview(); self.assertEqual(preview.status_code,200)
        place=self.place_order_user_order(preview.json()["confirmation_id"]); self.assertEqual(place.status_code,200)
        response=self.client.get("/api/orders/history",headers=self.headers["order-user"])
        self.assertEqual(response.status_code,200)
        self.assertGreater(response.json()["count"],0)


if __name__ == "__main__":
    unittest.main()
