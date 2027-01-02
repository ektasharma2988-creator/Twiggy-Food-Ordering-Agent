import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.core import geocoding
from backend.app.core.database import SessionLocal
from backend.app.main import app
from backend.app.models.entities import Restaurant
from backend.app.services.import_restaurants import import_files

# Test-only fixtures. These are not real businesses and are never seeded.
HERE = (18.6725, 78.0941)
KM = 1 / 111.195  # degrees of latitude per kilometre


class LocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()
        folder = Path(tempfile.mkdtemp())
        restaurants = "name,city,state,address,latitude,longitude,cuisine,rating,avg_prep_minutes,phone,delivery_pin_codes\n"
        dishes = "restaurant_name,city,name,price,cuisine,is_veg,is_jain_friendly,allergens\n"
        for km, veg in ((0.5, "yes"), (2, "no"), (4, "yes"), (8, "yes"), (12, "yes")):
            name = f"TEST {km}"
            restaurants += f"{name},Nizamabad,Telangana,Test,{HERE[0] + km * KM},{HERE[1]},Test,4,20,,503001\n"
            dishes += f"{name},Nizamabad,Meal {km},{int(km * 100)},Biryani,{veg},no,\n"
        (folder / "r.csv").write_text(restaurants)
        (folder / "d.csv").write_text(dishes)
        db = SessionLocal()
        import_files(db, folder / "r.csv", folder / "d.csv")
        import_files(db, folder / "r.csv", folder / "d.csv")  # re-running must not duplicate
        db.close()

    @classmethod
    def tearDownClass(cls):
        # Leave no TEST restaurants behind in the developer's database.
        db = SessionLocal()
        for restaurant in db.query(Restaurant).filter(Restaurant.name.like("TEST %")):
            db.delete(restaurant)
        db.commit()
        db.close()
        cls.client.__exit__(None, None, None)

    def names(self, **extra):
        response = self.client.get("/api/restaurants", params={"lat": HERE[0], "lng": HERE[1], **extra})
        self.assertEqual(response.status_code, 200, response.text)
        # Demo restaurants share the area; only the fixtures are checked.
        return [r["name"] for r in response.json()["restaurants"] if r["name"].startswith("TEST ")]

    def test_each_radius(self):
        all_names = ["TEST 0.5", "TEST 2", "TEST 4", "TEST 8", "TEST 12"]
        for radius, count in ((1, 1), (3, 2), (5, 3), (10, 4)):
            self.assertEqual(self.names(radius_km=radius), all_names[:count])
        self.assertEqual(self.names(), all_names[:3])  # default 5 km

    def test_filters_combine_with_location(self):
        self.assertEqual(self.names(veg=True, max_price=300), ["TEST 0.5"])
        self.assertEqual(self.names(dish_cuisine="Biryani", radius_km=10, veg=False), ["TEST 2"])
        self.assertEqual(self.names(jain=True), [])

    def test_city_search_still_works(self):
        response = self.client.get("/api/restaurants", params={"city": "Hyderabad"})
        self.assertGreater(response.json()["count"], 0)

    def test_autocomplete_and_saved_location(self):
        feature = {"properties": {"name": "Nizamabad", "type": "city", "state": "Telangana", "countrycode": "IN"},
                   "geometry": {"coordinates": [HERE[1], HERE[0]]}}
        with patch.object(geocoding, "_request", return_value=[feature]):
            geocoding.search_places.cache_clear()
            place = self.client.get("/api/locations/search", params={"q": "Niz"}).json()["places"][0]
        self.assertEqual(place["label"], "Nizamabad, Telangana")
        self.assertEqual(self.client.put("/api/me/location", json=place).status_code, 401)
        token = self.client.post("/api/auth/register", json={
            "name": "Asha", "email": f"{uuid4().hex}@example.com",
            "password": "password123", "location": {"label": "Hyderabad, Telangana", "city": "Hyderabad", "latitude": 17.385, "longitude": 78.4867},
        }).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        self.assertEqual(self.client.put("/api/me/location", json=place, headers=headers).status_code, 200)
        self.assertEqual(self.client.get("/api/me/location", headers=headers).json()["location"]["city"], "Nizamabad")

        # Order from an imported Nizamabad restaurant.
        dish_id = None
        found = self.client.get("/api/restaurants", params={"lat": HERE[0], "lng": HERE[1]}, headers=headers).json()
        for restaurant in found["restaurants"]:
            menu = self.client.get(f"/api/restaurants/{restaurant['id']}/menu", headers=headers).json()
            items = menu.get("dishes") or menu.get("menu") or []
            if items:
                dish_id = items[0]["id"]
                break
        self.assertIsNotNone(dish_id)
        added = self.client.post("/api/cart/items", json={"dish_id": dish_id, "quantity": 1}, headers=headers)
        self.assertEqual(added.status_code, 200, added.text)
        address = self.client.post("/api/addresses", json={
            "recipient_name": "Asha", "phone": "9876543210", "address_line1": "1-2",
            "address_line2": "Test Road", "city": "Nizamabad", "state": "Telangana", "postal_code": "503001",
            "latitude": 18.6725, "longitude": 78.0941,
        }, headers=headers)
        self.assertLess(address.status_code, 300, address.text)
        preview = self.client.post("/api/orders/preview", json={"address_id": address.json()["id"]}, headers=headers)
        self.assertEqual(preview.status_code, 200, preview.text)


if __name__ == "__main__":
    unittest.main()
