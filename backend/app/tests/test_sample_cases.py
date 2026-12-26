
import json
import unittest
from pathlib import Path


TEST_CASE_FILE = Path(__file__).with_name("sample_test_cases.json")


class TestSampleTestCases(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with open(TEST_CASE_FILE, "r", encoding="utf-8") as file:
            cls.data = json.load(file)

        cls.test_cases = cls.data["test_cases"]

    def test_project_name(self):
        self.assertEqual(
            self.data["project"],
            "Twiggy Food Ordering Agent"
        )

    def test_total_test_cases(self):
        self.assertEqual(len(self.test_cases), 40)

    def test_unique_test_ids(self):
        ids = [case["id"] for case in self.test_cases]

        self.assertEqual(len(ids), len(set(ids)))

    def test_all_required_fields(self):
        required_fields = {
            "id",
            "category",
            "input",
            "expected_output",
            "required_parameters",
            "expected_tool_backend_operation",
            "actual_output",
            "status",
        }

        for case in self.test_cases:
            with self.subTest(test_id=case.get("id")):
                self.assertTrue(
                    required_fields.issubset(case.keys())
                )

    def test_no_empty_fields(self):
        for case in self.test_cases:
            with self.subTest(test_id=case.get("id")):
                self.assertTrue(case["id"].strip())
                self.assertTrue(case["category"].strip())
                self.assertTrue(case["input"].strip())
                self.assertTrue(case["expected_output"].strip())
                self.assertIsInstance(case["required_parameters"], dict)
                self.assertTrue(case["expected_tool_backend_operation"].strip())
                self.assertTrue(case["actual_output"].strip())
                self.assertIn(
                    case["status"],
                    {"PASS", "FAIL", "NOT_TESTED", "BLOCKED"},
                )

    def test_test_id_sequence(self):
        expected_ids = [
            f"TC{i:03d}" for i in range(1, 41)
        ]

        actual_ids = [
            case["id"] for case in self.test_cases
        ]

        self.assertEqual(actual_ids, expected_ids)

    def test_category_coverage(self):
        categories = {
            case["category"] for case in self.test_cases
        }

        expected_categories = {
            "Restaurant Discovery",
            "Menu Retrieval",
            "Dietary Preferences",
            "Allergen Handling",
            "Budget",
            "Cart Management",
            "Checkout",
            "Order Management",
            "Genie AI"
        }

        self.assertTrue(
            expected_categories.issubset(categories)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
