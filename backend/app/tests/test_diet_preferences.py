import unittest
from types import SimpleNamespace

from backend.app.core.diet import dish_allowed
from genie.app import apply_preferences


def dish(name, veg, jain, allergens=()):
    return {"name": name, "is_veg": veg, "is_jain_friendly": jain, "allergens": list(allergens)}


MENU = [
    dish("Jain dal", True, True),
    dish("Aloo paratha", True, False),
    dish("Chicken curry", False, False),
    dish("Peanut chaat", True, False, ["Peanuts"]),
]


def offered(diet, allergens=()):
    data = {"restaurants": [{"name": "A", "menu_details": {"menu": MENU}}]}
    user = SimpleNamespace(diet=diet, allergens=list(allergens))
    result = apply_preferences(data, user)
    return [d["name"] for r in result["restaurants"] for d in r["menu_details"]["menu"]]


class DietTests(unittest.TestCase):
    def test_each_preference(self):
        self.assertEqual(offered("jain"), ["Jain dal"])
        self.assertEqual(offered("veg"), ["Jain dal", "Aloo paratha", "Peanut chaat"])
        self.assertEqual(len(offered("nonveg")), 4)
        self.assertEqual(len(offered("none")), 4)

    def test_allergens_are_removed(self):
        self.assertNotIn("Peanut chaat", offered("none", ["Peanuts"]))

    def test_unknown_values_are_not_treated_as_safe(self):
        self.assertFalse(dish_allowed("veg", None, None))
        self.assertFalse(dish_allowed("jain", True, None))


if __name__ == "__main__":
    unittest.main()
