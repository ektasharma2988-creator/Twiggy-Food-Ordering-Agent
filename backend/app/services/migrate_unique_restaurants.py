import json
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE = PROJECT_ROOT / "twiggy.db"
MANIFEST = PROJECT_ROOT / "frontend" / "public" / "images" / "restaurants" / "manifest.json"


CITY_STARTS = {
    "Hyderabad": 1,
    "Bengaluru": 11,
    "Mumbai": 21,
    "Delhi NCR": 31,
    "Chennai": 41,
    "Pune": 51,
    "Kolkata": 61,
    "Ahmedabad": 71,
    "Jaipur": 81,
    "Lucknow": 91,
    "Kochi": 101,
    "Chandigarh": 111,
}


def migrate(database_path: Path = DATABASE, manifest_path: Path = MANIFEST) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if len(manifest) != 120:
        raise RuntimeError("Restaurant manifest must contain exactly 120 entries")

    names = [entry["name"] for entry in manifest]
    images = [entry["image_url"] for entry in manifest]
    if len(set(names)) != 120:
        raise RuntimeError("Restaurant names are not unique")
    if len(set(images)) != 120:
        raise RuntimeError("Restaurant image assignments are not unique")

    connection = sqlite3.connect(database_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        before_restaurants = connection.execute(
            "SELECT COUNT(*) FROM restaurants"
        ).fetchone()[0]
        before_dishes = connection.execute("SELECT COUNT(*) FROM dishes").fetchone()[0]
        before_dish_relationships = connection.execute(
            "SELECT COUNT(*), COUNT(DISTINCT restaurant_id) FROM dishes"
        ).fetchone()

        for entry in manifest:
            restaurant_id = entry["id"]
            city = entry["city"]
            expected = CITY_STARTS[city] <= restaurant_id < CITY_STARTS[city] + 10
            if not expected:
                raise RuntimeError(
                    f"Restaurant ID {restaurant_id} is outside city block {city}"
                )
            row = connection.execute(
                "SELECT city FROM restaurants WHERE id = ?", (restaurant_id,)
            ).fetchone()
            if not row:
                raise RuntimeError(f"Restaurant ID {restaurant_id} not found")
            if row[0] != city:
                raise RuntimeError(
                    f"Ambiguous mapping: ID {restaurant_id} is {row[0]}, expected {city}"
                )

            connection.execute(
                "UPDATE restaurants SET name = ?, image_url = ? WHERE id = ?",
                (entry["name"], entry["image_url"], restaurant_id),
            )

        connection.commit()
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        after_restaurants = connection.execute(
            "SELECT COUNT(*) FROM restaurants"
        ).fetchone()[0]
        after_dishes = connection.execute("SELECT COUNT(*) FROM dishes").fetchone()[0]
        after_dish_relationships = connection.execute(
            "SELECT COUNT(*), COUNT(DISTINCT restaurant_id) FROM dishes"
        ).fetchone()
        if (
            before_restaurants != after_restaurants
            or before_dishes != after_dishes
            or before_dish_relationships != after_dish_relationships
        ):
            raise RuntimeError("Catalogue integrity changed during migration")
        return {
            "restaurants_updated": after_restaurants,
            "dishes": after_dishes,
            "dish_relationships": after_dish_relationships,
            "integrity": integrity,
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    print(migrate())
