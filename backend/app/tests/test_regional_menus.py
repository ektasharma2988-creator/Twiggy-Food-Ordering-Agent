import unittest

from backend.app.services.regional_menus import EXTRA_CODES, load_menus, pick_dishes


class TestRegionalMenus(unittest.TestCase):
    def test_every_restaurant_menu(self):
        menus = load_menus()
        self.assertEqual(len(menus), 12)
        for city, menu in menus.items():
            for slot in range(10):
                chosen = pick_dishes(menu, slot)
                with self.subTest(city=city, slot=slot):
                    self.assertEqual(len({d["name"] for d in chosen}), 25)
                    regional = [d for d in chosen if d["code"] not in EXTRA_CODES]
                    self.assertGreaterEqual(len(regional), 15)
                    self.assertTrue(any(d["diet"] == "j" for d in chosen))
                    self.assertTrue(any(d["diet"] == "n" for d in chosen))


if __name__ == "__main__":
    unittest.main()
