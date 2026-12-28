import unittest
from types import SimpleNamespace

from backend.app.core.cities import SUPPORTED_CITIES
from backend.app.core.geo import CITY_CENTRES, restaurant_location


class GeoTests(unittest.TestCase):
    def test_every_city_has_a_centre(self):
        self.assertEqual(set(CITY_CENTRES), set(SUPPORTED_CITIES))

    def test_sample_position_is_repeatable_and_near_the_centre(self):
        place = SimpleNamespace(id=7, city="Pune", distance_km=3.0)
        latitude, longitude = restaurant_location(place)
        self.assertEqual((latitude, longitude), restaurant_location(place))
        self.assertLess(abs(latitude - CITY_CENTRES["Pune"][0]), 0.05)
        self.assertLess(abs(longitude - CITY_CENTRES["Pune"][1]), 0.05)

    def test_unknown_city(self):
        self.assertEqual(restaurant_location(SimpleNamespace(id=1, city="Nagpur", distance_km=1)), (None, None))


if __name__ == "__main__":
    unittest.main()
