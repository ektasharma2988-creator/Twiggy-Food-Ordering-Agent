import unittest

from pydantic import ValidationError

from backend.app.core.cities import SUPPORTED_CITIES, city_mentioned, normalize_city
from backend.app.schemas.auth import RegisterRequest
from genie.app import chat_city


class Customer:
    city = "Pune"


def registration(**extra):
    return RegisterRequest(name="Asha", email="asha@example.com", password="password123", **extra)


class CityTests(unittest.TestCase):
    def test_twelve_cities(self):
        self.assertEqual(len(SUPPORTED_CITIES), 12)

    def test_registration_requires_a_location(self):
        place = {"label": "Nagpur", "city": "Nagpur", "latitude": 21.1458, "longitude": 79.0882}
        self.assertEqual(registration(location=place).location.city, "Nagpur")
        for extra in ({}, {"city": "Hyderabad"}, {"location": {"label": "x", "latitude": 0, "longitude": 0}}):
            with self.assertRaises(ValidationError):
                registration(**extra)

    def test_genie_uses_saved_city(self):
        self.assertEqual(chat_city("veg food under 300", Customer()), "Pune")
        self.assertEqual(chat_city("I want a Bombay Chicken Biryani", Customer()), "Pune")
        self.assertEqual(chat_city("Hyderabadi biryani please", Customer()), "Pune")

    def test_named_city_wins(self):
        self.assertEqual(chat_city("desserts in Jaipur", Customer()), "Jaipur")
        self.assertEqual(city_mentioned("any pizza in bombay?"), "Mumbai")
        self.assertEqual(city_mentioned("show Delhi NCR restaurants"), "Delhi NCR")

    def test_unserved_city_is_not_replaced(self):
        self.assertEqual(chat_city("veg food in Nagpur", Customer()), "Nagpur")
        self.assertEqual(chat_city("any dosa near vizag?", Customer()), "Visakhapatnam")
        self.assertEqual(chat_city("I want Mysore Pak", Customer()), "Pune")

    def test_unknown_city(self):
        self.assertIsNone(normalize_city("Nagpur"))


if __name__ == "__main__":
    unittest.main()
