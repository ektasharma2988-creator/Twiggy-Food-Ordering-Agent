import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.core import geocoding
from backend.app.core.database import SessionLocal
from backend.app.core.pricing import delivery_fee, gst
from backend.app.main import app
from backend.app.models.entities import Restaurant, RestaurantDelivery

CENTRE = {"label": "Nizamabad", "city": "Nizamabad", "latitude": 18.6725, "longitude": 78.0941}
ADDRESS = {
    "recipient_name": "Asha", "phone": "9876543210", "address_line1": "1-2", "building": "Sai Towers",
    "address_line2": "Test Road", "city": "Nizamabad", "state": "Telangana", "postal_code": "503001",
}


class PlatformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def account(self):
        email = f"{uuid4().hex}@example.com"
        made = self.client.post("/api/auth/register", json={
            "name": "Asha", "email": email, "password": "password123", "location": CENTRE}).json()
        return email, {"Authorization": f"Bearer {made['access_token']}"}

    def nearest_dish(self):
        found = self.client.get("/api/restaurants", params={"lat": 18.6725, "lng": 78.0941, "radius_km": 1}).json()
        restaurant = found["restaurants"][0]
        menu = self.client.get(f"/api/restaurants/{restaurant['id']}/menu").json()
        return restaurant, menu

    def test_fee_and_tax(self):
        self.assertEqual([delivery_fee(d) for d in (None, 0.5, 2, 2.1, 5)], [25, 25, 25, 33, 49])
        self.assertEqual(gst(200), 10)

    def test_checkout_charges_and_pin_requirement(self):
        _, headers = self.account()
        restaurant, menu = self.nearest_dish()
        dishes = menu.get("dishes") or menu.get("menu") or menu
        self.client.post("/api/cart/items", json={"dish_id": dishes[0]["id"], "quantity": 1}, headers=headers)
        unpinned = self.client.post("/api/addresses", json=ADDRESS, headers=headers).json()
        self.assertEqual(unpinned["building"], "Sai Towers")
        refused = self.client.post("/api/orders/preview", json={"address_id": unpinned["id"]}, headers=headers)
        self.assertEqual(refused.status_code, 422)

        pinned = self.client.post("/api/addresses", json={
            **ADDRESS, "latitude": 18.6725, "longitude": 78.0941}, headers=headers).json()
        preview = self.client.post("/api/orders/preview", json={"address_id": pinned["id"]}, headers=headers).json()
        self.assertEqual(preview["delivery_charge"], 25)
        self.assertEqual(preview["taxes_or_fees"], gst(preview["subtotal"]))
        self.assertEqual(preview["payable_total"],
                         round(preview["subtotal"] + 25 + preview["taxes_or_fees"], 2))
        placed = self.client.post("/api/orders/place",
                                  json={"confirmation_id": preview["confirmation_id"]}, headers=headers).json()
        self.assertEqual(placed["total"], preview["payable_total"])

    def test_restaurant_delivery_radius_limits_discovery(self):
        restaurant, _ = self.nearest_dish()
        params = {"lat": 18.6725, "lng": 78.0941, "radius_km": 10}
        ids = lambda: [r["id"] for r in self.client.get("/api/restaurants", params=params).json()["restaurants"]]
        with SessionLocal() as db:
            db.add(RestaurantDelivery(restaurant_id=restaurant["id"], radius_km=0.1))
            db.commit()
        try:
            self.assertNotIn(restaurant["id"], ids())
        finally:
            with SessionLocal() as db:
                db.delete(db.get(RestaurantDelivery, restaurant["id"]))
                db.commit()
        self.assertIn(restaurant["id"], ids())

    def test_verify_then_log_in_with_a_code(self):
        email, headers = self.account()
        phone = "9" + str(uuid4().int)[:9]
        with patch.dict(os.environ, {"OTP_DEBUG": "true"}), \
                patch("backend.app.core.otp.new_code", return_value="123456"), \
                patch("backend.app.api.verification_routes.RESEND_AFTER", __import__("datetime").timedelta(0)):
            sent = self.client.post("/api/auth/verification/send",
                                    json={"channel": "phone", "phone": phone}, headers=headers)
            self.assertEqual(sent.status_code, 200, sent.text)
            confirm = "/api/auth/verification/confirm"
            self.assertEqual(self.client.post(confirm, json={"code": "000000"}, headers=headers).status_code, 400)
            self.assertTrue(self.client.post(confirm, json={"code": "123456"}, headers=headers).json()["phone_verified"])
            self.assertEqual(self.client.post(confirm, json={"code": "123456"}, headers=headers).status_code, 400)

            # An unverified email cannot be used, and gets the same reply.
            self.client.post("/api/auth/code/send", json={"identifier": email})
            body = {"identifier": email, "code": "123456"}
            self.assertEqual(self.client.post("/api/auth/code/login", json=body).status_code, 400)

            self.client.post("/api/auth/code/send", json={"identifier": phone})
            login = self.client.post("/api/auth/code/login", json={"identifier": phone, "code": "123456"})
            self.assertEqual(login.json()["user"]["email"], email, login.text)

    def test_five_wrong_codes_lock_the_code(self):
        _, headers = self.account()
        with patch.dict(os.environ, {"OTP_DEBUG": "true"}), \
                patch("backend.app.core.otp.new_code", return_value="123456"):
            self.client.post("/api/auth/verification/send", json={"channel": "email"}, headers=headers)
            for _ in range(5):
                self.client.post("/api/auth/verification/confirm", json={"code": "000000"}, headers=headers)
            right = self.client.post("/api/auth/verification/confirm", json={"code": "123456"}, headers=headers)
            again = self.client.post("/api/auth/verification/send", json={"channel": "email"}, headers=headers)
        self.assertEqual((right.status_code, again.status_code), (400, 429))

    def test_codes_are_off_until_configured(self):
        _, headers = self.account()
        with patch.dict(os.environ, {"OTP_DEBUG": "", "BREVO_API_KEY": "", "TWILIO_AUTH_TOKEN": ""}):
            self.assertEqual(self.client.get("/api/auth/code-channels").json(), {"channels": []})
            sent = self.client.post("/api/auth/verification/send", json={"channel": "email"}, headers=headers)
        self.assertEqual(sent.status_code, 503)

    def test_repeated_wrong_passwords_are_blocked(self):
        email, _ = self.account()
        codes = [self.client.post("/api/auth/login", json={"email": email, "password": "wrong-password"}).status_code
                 for _ in range(11)]
        self.assertEqual((codes[0], codes[-1]), (401, 429))

    def test_pin_code_search(self):
        with patch.object(geocoding, "_pin_places", return_value=({"label": "503001"},)) as lookup:
            geocoding.search_places.cache_clear()
            self.assertEqual(geocoding.search_places("503001"), ({"label": "503001"},))
        lookup.assert_called_once_with("503001")
        geocoding.search_places.cache_clear()


if __name__ == "__main__":
    unittest.main()
