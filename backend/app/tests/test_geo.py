import unittest

from backend.app.core.cities import SUPPORTED_CITIES
from backend.app.core.geo import CITY_CENTRES


class GeoTests(unittest.TestCase):
    def test_every_city_has_a_centre(self):
        self.assertEqual(set(CITY_CENTRES), set(SUPPORTED_CITIES))


if __name__ == "__main__":
    unittest.main()
