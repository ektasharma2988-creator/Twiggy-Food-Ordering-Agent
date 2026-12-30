import json
import sqlite3
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE = PROJECT_ROOT / "twiggy.db"
MANIFEST = (
    PROJECT_ROOT
    / "frontend"
    / "public"
    / "images"
    / "restaurants"
    / "manifest.json"
)
IMAGE_ROOT = MANIFEST.parent


class TestUniqueRestaurantCatalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = sqlite3.connect(":memory:")
        source = sqlite3.connect(DATABASE)
        source.backup(cls.connection)
        source.close()
        cls.connection.execute(
            "DELETE FROM dishes WHERE restaurant_id IN "
            "(SELECT id FROM restaurants WHERE name LIKE 'Demo %')"
        )
        cls.connection.execute("DELETE FROM restaurants WHERE name LIKE 'Demo %'")
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.connection.close()

    def test_catalogue_counts_and_cities(self):
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0],
            120,
        )
        city_counts = dict(
            self.connection.execute(
                "SELECT city, COUNT(*) FROM restaurants GROUP BY city"
            ).fetchall()
        )
        self.assertEqual(len(city_counts), 12)
        self.assertTrue(all(count == 10 for count in city_counts.values()))

    def test_unique_names(self):
        names = [
            row[0]
            for row in self.connection.execute(
                "SELECT name FROM restaurants"
            ).fetchall()
        ]
        self.assertEqual(len(names), 120)
        self.assertEqual(len(set(names)), 120)
        self.assertTrue(all(name.strip() for name in names))

    def test_dishes_relationships(self):
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM dishes").fetchone()[0],
            3000,
        )
        dish_counts = [
            row[0]
            for row in self.connection.execute(
                "SELECT COUNT(*) FROM dishes GROUP BY restaurant_id"
            ).fetchall()
        ]
        self.assertEqual(len(dish_counts), 120)
        self.assertTrue(all(count == 25 for count in dish_counts))
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(DISTINCT restaurant_id) FROM dishes"
            ).fetchone()[0],
            120,
        )

    def test_manifest_unique_and_files_exist(self):
        self.assertEqual(len(self.manifest), 120)
        image_urls = [entry["image_url"] for entry in self.manifest]
        self.assertEqual(len(set(image_urls)), 120)
        for entry in image_urls:
            relative = entry.lstrip("/")
            file_path = PROJECT_ROOT / "frontend" / "public" / relative.replace(
                "images/", "images/", 1
            )
            self.assertTrue(file_path.exists(), entry)

    def test_database_image_assignments(self):
        for entry in self.manifest:
            row = self.connection.execute(
                "SELECT name, image_url FROM restaurants WHERE id = ?",
                (entry["id"],),
            ).fetchone()
            self.assertEqual(row[0], entry["name"])
            self.assertEqual(row[1], entry["image_url"])


if __name__ == "__main__":
    unittest.main()
