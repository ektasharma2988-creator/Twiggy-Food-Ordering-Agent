import unittest
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.main import app
from genie.app import chat_area

NIZAMABAD = {"label": "Nizamabad, Telangana", "city": "Nizamabad", "state": "Telangana",
             "latitude": 18.6725, "longitude": 78.0941}
SECUNDERABAD = {"label": "Secunderabad, Telangana", "city": "Secunderabad",
                "latitude": 17.4399, "longitude": 78.4983}


class LoginLocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def register(self, **extra):
        return self.client.post("/api/auth/register", json={
            "name": "Asha", "email": f"{uuid4().hex}@example.com", "password": "password123", **extra,
        })

    def test_signup_needs_a_location(self):
        self.assertEqual(self.register().status_code, 422)
        self.assertEqual(self.register(city="Hyderabad").status_code, 422)

    def test_location_is_saved_and_survives_login(self):
        created = self.register(location=NIZAMABAD).json()
        self.assertEqual(created["user"]["city"], "Nizamabad")
        login = self.client.post("/api/auth/login", json={
            "email": created["user"]["email"], "password": "password123"}).json()
        headers = {"Authorization": f"Bearer {login['access_token']}"}
        saved = self.client.get("/api/me/location", headers=headers).json()
        self.assertEqual((saved["city"], saved["location"]["latitude"]), ("Nizamabad", 18.6725))

        changed = self.client.put("/api/me/location", json=SECUNDERABAD, headers=headers).json()
        self.assertEqual(changed["city"], "Hyderabad")
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).json()["city"], "Hyderabad")

    def test_city_restaurants_without_a_position_and_no_other_city(self):
        params = {"lat": 17.385, "lng": 78.4867, "radius_km": 1, "city": "Hyderabad"}
        self.assertEqual(self.client.get("/api/restaurants", params=params).json()["count"], 0)
        found = self.client.get("/api/restaurants", params={**params, "include_city": True}).json()["restaurants"]
        self.assertGreater(len(found), 0)
        self.assertEqual({item["city"] for item in found}, {"Hyderabad"})
        self.assertTrue(all(item["distance_km"] is None for item in found))

    def test_genie_uses_the_saved_location(self):
        saved = SimpleNamespace(**NIZAMABAD, locality="", postal_code="")
        for message in ("veg food", "biryani in Nizamabad"):
            city, near = chat_area(message, None, saved, 3)
            self.assertEqual((city, near["radius_km"], near["include_city"]), ("Nizamabad", 3, True))
        self.assertEqual(chat_area("desserts in Pune", None, saved, 3), ("Pune", None))


if __name__ == "__main__":
    unittest.main()
