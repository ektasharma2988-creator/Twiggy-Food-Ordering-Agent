import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app.api.tracking_routes import STATUSES
from backend.app.main import app
from backend.app.services.demo_nearby import CENTRE

KEY = "test-staff-key-0123456789"
HERE = {"lat": CENTRE[0], "lng": CENTRE[1]}


class DemoAndTrackingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def customer(self):
        token = self.client.post("/api/auth/register", json={
            "name": "Asha", "email": f"{uuid4().hex}@example.com", "password": "password123",
            "location": {"label": "Hyderabad, Telangana", "city": "Hyderabad", "latitude": 17.385, "longitude": 78.4867}, "diet": "none",
        }).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def address(self, headers, latitude=CENTRE[0], longitude=CENTRE[1]):
        response = self.client.post("/api/addresses", headers=headers, json={
            "recipient_name": "Asha", "phone": "9876543210", "address_line1": "1-2",
            "address_line2": "Test Road", "city": "Nizamabad", "state": "Telangana",
            "postal_code": "503001", "latitude": latitude, "longitude": longitude,
        })
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def demo_order(self, headers):
        found = self.client.get("/api/restaurants", params={**HERE, "radius_km": 1}, headers=headers).json()
        restaurant = next(r for r in found["restaurants"] if r["name"] == "Demo Tiffin House")
        self.assertTrue(restaurant["is_demo"])
        dish = self.client.get(f"/api/restaurants/{restaurant['id']}/menu", headers=headers).json()["menu"][0]
        self.client.post("/api/cart/items", json={"dish_id": dish["id"], "quantity": 1}, headers=headers)

    def place(self, headers):
        self.demo_order(headers)
        address = self.address(headers)
        preview = self.client.post("/api/orders/preview", json={"address_id": address["id"]}, headers=headers)
        self.assertEqual(preview.status_code, 200, preview.text)
        order = preview.json()["confirmation_id"]
        self.client.post("/api/orders/place", json={"confirmation_id": order}, headers=headers)
        return order

    def test_demo_radius(self):
        for radius, count in ((1, 2), (3, 4), (5, 6), (10, 8)):
            found = self.client.get("/api/restaurants", params={**HERE, "radius_km": radius}).json()["restaurants"]
            demo = [r for r in found if r["is_demo"]]
            self.assertEqual(len(demo), count, radius)
            self.assertTrue(all(r["distance_km"] <= radius for r in demo))

    def test_far_pin_is_refused(self):
        headers = self.customer()
        self.demo_order(headers)
        far = self.address(headers, latitude=CENTRE[0] + 0.5)
        preview = self.client.post("/api/orders/preview", json={"address_id": far["id"]}, headers=headers)
        self.assertEqual(preview.status_code, 422, preview.text)

    def test_address_pin_can_be_edited(self):
        headers = self.customer()
        address = self.address(headers)
        updated = self.client.put(f"/api/addresses/{address['id']}", json={"latitude": 18.7}, headers=headers)
        self.assertEqual(updated.json()["latitude"], 18.7)
        self.assertEqual(updated.json()["longitude"], CENTRE[1])

    def test_status_moves_only_when_staff_move_it(self):
        headers = self.customer()
        order = self.place(headers)
        url = f"/api/orders/{order}/tracking"
        tracking = self.client.get(url, headers=headers).json()
        self.assertEqual(tracking["status"], "PLACED")
        self.assertEqual([s["status"] for s in tracking["steps"] if s["at"]], ["PLACED"])
        self.assertIsNone(tracking["partner"])
        self.assertEqual(self.client.get(url, headers=self.customer()).status_code, 404)

        move = f"/api/staff/orders/{order}/status"
        with patch.dict(os.environ, {"STAFF_API_KEY": ""}):
            self.assertEqual(self.client.get("/api/staff/orders").status_code, 503)
        with patch.dict(os.environ, {"STAFF_API_KEY": KEY}):
            staff = {"X-Staff-Key": KEY}
            self.assertEqual(self.client.get("/api/staff/orders", headers=headers).status_code, 401)
            skip = self.client.post(move, json={"status": "DELIVERED"}, headers=staff)
            self.assertEqual(skip.status_code, 409)
            for status in STATUSES[1:]:
                body = {"status": status}
                if status == "PARTNER_ASSIGNED":
                    self.assertEqual(self.client.post(move, json=body, headers=staff).status_code, 422)
                    body.update(partner_name="Ravi", partner_phone="9876500000")
                self.assertEqual(self.client.post(move, json=body, headers=staff).status_code, 200, status)

        tracking = self.client.get(url, headers=headers).json()
        self.assertEqual(tracking["status"], "DELIVERED")
        self.assertTrue(all(step["at"] for step in tracking["steps"]))
        self.assertEqual(tracking["partner"]["name"], "Ravi")

    def test_eval_token_is_off_by_default(self):
        with patch.dict(os.environ, {"ENABLE_EVAL_TOKEN": ""}):
            self.assertEqual(self.client.post("/api/eval/token", json={}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
