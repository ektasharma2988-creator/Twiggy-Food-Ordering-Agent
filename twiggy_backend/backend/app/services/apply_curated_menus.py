import argparse
import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import engine, SessionLocal
from backend.app.models.entities import (
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderItem,
)


# ============================================================
# CONFIGURATION
# ============================================================

EXPECTED_RESTAURANTS = 120
EXPECTED_DISHES = 3000
DISHES_PER_RESTAURANT = 25

CSV_FILE = Path("twiggy_menu_dry_run_v3.csv")
BACKUP_DIR = Path("backups")

DISH_FIELDS = [
    "name",
    "description",
    "price",
    "is_veg",
    "is_jain_friendly",
    "spice_level",
    "allergens",
    "prep_time_minutes",
    "available",
    "category",
    "cuisine",
    "image_url",
    "ingredients",
    "portion_size",
    "calories",
    "protein_g",
    "carbs_g",
    "fat_g",
    "customization_options",
    "add_ons",
    "is_sample",
]

JSON_FIELDS = {
    "allergens",
    "ingredients",
    "customization_options",
    "add_ons",
}

BOOL_FIELDS = {
    "is_veg",
    "is_jain_friendly",
    "available",
    "is_sample",
}

INT_FIELDS = {
    "prep_time_minutes",
    "calories",
}

FLOAT_FIELDS = {
    "price",
    "protein_g",
    "carbs_g",
    "fat_g",
}

SUPPORTED_CUISINES = {
    "North Indian",
    "South Indian",
    "Chinese",
    "Pizza",
    "Biryani",
    "Healthy",
    "Desserts",
}

EXPECTED_CATEGORY_COUNTS = {
    "Biryani": 240,
    "Chinese": 382,
    "Desserts": 477,
    "Healthy": 535,
    "North Indian": 633,
    "Pizza": 336,
    "South Indian": 397,
}

# Existing baseline from the earlier read-only inspection.
EXPECTED_ORDER_FINGERPRINT = (
    "3614bdc331f95d605e02003fdc99d84a"
    "1288c92a17c4062ca9ca159149258ce8"
)


# ============================================================
# VALUE CONVERSION
# ============================================================

def parse_bool(value):
    value = str(value).strip().lower()

    if value == "true":
        return True
    if value == "false":
        return False

    raise ValueError(f"Invalid Boolean value: {value!r}")


def parse_value(field, value):
    if field in JSON_FIELDS:
        parsed = json.loads(value)

        if not isinstance(parsed, (list, dict)):
            raise ValueError(
                f"{field} must contain a JSON list or object."
            )

        return parsed

    if field in BOOL_FIELDS:
        return parse_bool(value)

    if field in INT_FIELDS:
        return int(value)

    if field in FLOAT_FIELDS:
        return float(value)

    return value


def same_value(first, second):
    if isinstance(first, float) or isinstance(second, float):
        try:
            return abs(float(first) - float(second)) < 0.000001
        except (TypeError, ValueError):
            return False

    return first == second


def read_report(path):
    if not path.exists():
        raise FileNotFoundError(
            f"CSV report not found: {path}"
        )

    with path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        rows = list(csv.DictReader(file))

    if not rows:
        raise ValueError("CSV report is empty.")

    return rows


# ============================================================
# DATABASE SNAPSHOTS
# ============================================================

def table_snapshot(session, model):
    table = model.__table__

    statement = select(table)

    primary_keys = list(table.primary_key.columns)

    if primary_keys:
        statement = statement.order_by(*primary_keys)

    return [
        dict(row)
        for row in session.execute(statement).mappings()
    ]


def order_fingerprint(session):
    import hashlib

    rows = session.query(OrderItem).order_by(
        OrderItem.id
    ).all()

    data = [
        {
            "id": item.id,
            "dish_name": item.dish_name,
            "price": float(item.price),
            "quantity": item.quantity,
        }
        for item in rows
    ]

    raw = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        raw.encode()
    ).hexdigest()


def protected_snapshots(session):
    return {
        "carts": table_snapshot(session, Cart),
        "cart_items": table_snapshot(session, CartItem),
        "orders": table_snapshot(session, Order),
        "order_items": table_snapshot(session, OrderItem),
    }


# ============================================================
# CSV AND DATABASE VALIDATION
# ============================================================

def validate_report(session, rows):
    errors = []

    restaurants = {
        item.id: item
        for item in session.query(Restaurant).all()
    }

    dishes = {
        item.id: item
        for item in session.query(Dish).all()
    }

    if len(restaurants) != EXPECTED_RESTAURANTS:
        errors.append(
            f"Database restaurant count is {len(restaurants)}."
        )

    if len(dishes) != EXPECTED_DISHES:
        errors.append(
            f"Database dish count is {len(dishes)}."
        )

    if len(rows) != EXPECTED_DISHES:
        errors.append(
            f"CSV has {len(rows)} records instead of 3000."
        )

    report_by_id = {}

    for row in rows:
        try:
            dish_id = int(row["dish_id"])
            restaurant_id = int(row["restaurant_id"])
        except (ValueError, KeyError):
            errors.append("Invalid dish or restaurant ID in CSV.")
            continue

        if dish_id in report_by_id:
            errors.append(
                f"Duplicate dish ID in CSV: {dish_id}"
            )
            continue

        report_by_id[dish_id] = row

        dish = dishes.get(dish_id)
        restaurant = restaurants.get(restaurant_id)

        if dish is None:
            errors.append(
                f"Dish ID {dish_id} does not exist."
            )
            continue

        if restaurant is None:
            errors.append(
                f"Restaurant ID {restaurant_id} does not exist."
            )
            continue

        if dish.restaurant_id != restaurant_id:
            errors.append(
                f"Dish {dish_id} has a different restaurant mapping."
            )

        if row["restaurant"] != restaurant.name:
            errors.append(
                f"Restaurant name mismatch for dish {dish_id}."
            )

        if row["city"] != restaurant.city:
            errors.append(
                f"Restaurant city mismatch for dish {dish_id}."
            )

        if row["primary_cuisine"] != restaurant.cuisine:
            errors.append(
                f"Primary cuisine mismatch for dish {dish_id}."
            )

        # Check that the CSV's current values are still fresh.
        for field in DISH_FIELDS:
            try:
                current_csv = parse_value(
                    field,
                    row[f"current_{field}"],
                )

                proposed = parse_value(
                    field,
                    row[f"proposed_{field}"],
                )
            except Exception as exc:
                errors.append(
                    f"Invalid {field} value for dish "
                    f"{dish_id}: {exc}"
                )
                continue

            database_value = getattr(dish, field)

            if not same_value(
                database_value,
                current_csv,
            ):
                errors.append(
                    f"Stale CSV: dish {dish_id}, field {field}."
                )

            changed = not same_value(
                current_csv,
                proposed,
            )

            if changed and field not in row["changed_fields"].split(", "):
                errors.append(
                    f"changed_fields mismatch for dish {dish_id}."
                )

            if not changed and field in row["changed_fields"].split(", "):
                errors.append(
                    f"Unexpected changed_fields entry for dish {dish_id}."
                )

        try:
            protected_flag = parse_bool(
                row["protected_cart_item"]
            )
            would_change = parse_bool(
                row["would_change"]
            )
        except ValueError as exc:
            errors.append(str(exc))
            continue

        actual_changes = any(
            not same_value(
                parse_value(field, row[f"current_{field}"]),
                parse_value(field, row[f"proposed_{field}"]),
            )
            for field in DISH_FIELDS
        )

        if actual_changes != would_change:
            errors.append(
                f"would_change mismatch for dish {dish_id}."
            )

        if protected_flag and actual_changes:
            errors.append(
                f"Protected dish {dish_id} contains changes."
            )

        try:
            proposed_cuisine = parse_value(
                "cuisine",
                row["proposed_cuisine"],
            )
            proposed_available = parse_bool(
                row["proposed_available"]
            )
            proposed_name = row["proposed_name"]
            proposed_price = float(row["proposed_price"])
        except Exception as exc:
            errors.append(
                f"Invalid proposed data for dish {dish_id}: {exc}"
            )
            continue

        if proposed_cuisine not in SUPPORTED_CUISINES:
            errors.append(
                f"Unsupported cuisine on dish {dish_id}."
            )

        if not proposed_available:
            errors.append(
                f"Dish {dish_id} is proposed unavailable."
            )

        if proposed_price <= 0:
            errors.append(
                f"Dish {dish_id} has a non-positive price."
            )

        if not proposed_name.strip():
            errors.append(
                f"Dish {dish_id} has an empty name."
            )

    if set(report_by_id) != set(dishes):
        errors.append(
            "CSV dish IDs do not exactly match database dish IDs."
        )

    # Exactly 25 dishes per restaurant in the CSV.
    restaurant_counts = {}

    for row in rows:
        try:
            rid = int(row["restaurant_id"])
            restaurant_counts[rid] = (
                restaurant_counts.get(rid, 0) + 1
            )
        except ValueError:
            pass

    if len(restaurant_counts) != EXPECTED_RESTAURANTS:
        errors.append(
            "CSV does not contain exactly 120 restaurant IDs."
        )

    for rid, count in restaurant_counts.items():
        if count != DISHES_PER_RESTAURANT:
            errors.append(
                f"Restaurant {rid} has {count} CSV dishes."
            )

    # Proposed category totals must match the reviewed CSV.
    category_counts = {}

    for row in rows:
        category = row["proposed_cuisine"]
        category_counts[category] = (
            category_counts.get(category, 0) + 1
        )

    if category_counts != EXPECTED_CATEGORY_COUNTS:
        errors.append(
            f"Category distribution mismatch: {category_counts}"
        )

    # Duplicate proposed dish names within one restaurant.
    seen_names = set()

    for row in rows:
        key = (
            int(row["restaurant_id"]),
            row["proposed_name"].strip().casefold(),
        )

        if key in seen_names:
            errors.append(
                f"Duplicate proposed dish name: {key}"
            )

        seen_names.add(key)

    # Current cart contents are authoritative.
    current_cart_ids = {
        item.dish_id
        for item in session.query(CartItem).all()
    }

    for dish_id in current_cart_ids:
        row = report_by_id.get(dish_id)

        if row is None:
            errors.append(
                f"Current cart dish {dish_id} is missing from CSV."
            )
            continue

        if not parse_bool(row["protected_cart_item"]):
            errors.append(
                f"Current cart dish {dish_id} is not marked protected."
            )

        if parse_bool(row["would_change"]):
            errors.append(
                f"Current cart dish {dish_id} would be changed."
            )

    return errors, report_by_id, current_cart_ids


# ============================================================
# SQLITE BACKUP
# ============================================================

def create_verified_backup():
    if engine.dialect.name != "sqlite":
        raise RuntimeError(
            "This safety script currently supports SQLite only."
        )

    database_name = engine.url.database

    if not database_name or database_name == ":memory:":
        raise RuntimeError(
            "Cannot create a file backup for this SQLite database."
        )

    database_path = Path(database_name)

    if not database_path.is_absolute():
        database_path = (Path.cwd() / database_path).resolve()

    if not database_path.exists():
        raise FileNotFoundError(
            f"Database file not found: {database_path}"
        )

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_path = (
        BACKUP_DIR /
        f"twiggy_before_menu_apply_{timestamp}.db"
    )

    source = sqlite3.connect(str(database_path))
    destination = sqlite3.connect(str(backup_path))

    try:
        source.backup(destination)
        destination.commit()

        result = destination.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if not result or result[0] != "ok":
            raise RuntimeError(
                f"Backup integrity check failed: {result}"
            )

        if backup_path.stat().st_size == 0:
            raise RuntimeError("Backup file is empty.")

    finally:
        destination.close()
        source.close()

    print(f"Verified backup: {backup_path}")
    return backup_path


# ============================================================
# APPLY
# ============================================================

def run():
    parser = argparse.ArgumentParser(
        description="Safely apply the reviewed Twiggy menu CSV."
    )

    parser.add_argument(
        "--csv",
        default=str(CSV_FILE),
        help="Path to the reviewed CSV report.",
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Request actual database updates.",
    )

    args = parser.parse_args()

    csv_path = Path(args.csv)

    print("\n========== TWIGGY MENU APPLY SAFETY CHECK ==========")

    if engine.dialect.name != "sqlite":
        raise RuntimeError(
            "Only SQLite databases are supported by this script."
        )

    rows = read_report(csv_path)

    session = SessionLocal()

    try:
        errors, report_by_id, cart_ids = validate_report(
            session,
            rows,
        )

        current_order_fingerprint = order_fingerprint(session)

        if (
            EXPECTED_ORDER_FINGERPRINT
            and current_order_fingerprint
            != EXPECTED_ORDER_FINGERPRINT
        ):
            errors.append(
                "Order-item fingerprint differs from the reviewed baseline."
            )

        if errors:
            print("\nVALIDATION FAILED:")
            for error in errors[:100]:
                print(" -", error)

            if len(errors) > 100:
                print(
                    f" ... and {len(errors) - 100} more errors."
                )

            raise RuntimeError(
                "Validation failed. No updates were made."
            )

        proposed_updates = [
            row for row in rows
            if parse_bool(row["would_change"])
        ]

        print("CSV records:", len(rows))
        print("Restaurants:", EXPECTED_RESTAURANTS)
        print("Dish records:", EXPECTED_DISHES)
        print("Proposed updates:", len(proposed_updates))
        print("Protected current cart dishes:", len(cart_ids))
        print("Order-item fingerprint: MATCH")
        print("CSV/database freshness: PASS")
        print("Category distribution: PASS")
        print("Restaurant dish counts: PASS")

    finally:
        session.close()

    if not args.apply:
        print("\nDRY RUN PASSED.")
        print("DATABASE CHANGES: NONE")
        print("No backup or database write was performed.")
        print(
            "\nTo request the separately protected apply mode, "
            "use --apply after reviewing this output."
        )
        return

    print("\nWARNING: APPLY MODE REQUESTED.")
    print("Stop the running backend before proceeding.")
    print("The script will create a verified backup first.")

    expected_confirmation = (
        f"APPLY {len(proposed_updates)} MENU UPDATES"
    )

    confirmation = input(
        f"\nType exactly '{expected_confirmation}' to continue: "
    ).strip()

    if confirmation != expected_confirmation:
        print("Confirmation did not match. No changes made.")
        return

    backup_path = create_verified_backup()

    # Re-open a fresh connection and acquire SQLite's write lock.
    connection = engine.connect()
    transaction_started = False
    session = None

    try:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        transaction_started = True

        session = Session(
           bind=connection,
           autoflush=False,
           expire_on_commit=False,
           join_transaction_mode="control_fully",
    )

        # Revalidate everything while holding the write lock.
        rows = read_report(csv_path)

        errors, report_by_id, cart_ids_now = validate_report(
            session,
            rows,
        )

        if errors:
            raise RuntimeError(
                "Fresh validation failed: " + "; ".join(errors[:10])
            )

        if cart_ids_now != cart_ids:
            raise RuntimeError(
                "Cart contents changed since initial validation."
            )

        before_protected = protected_snapshots(session)

        before_order_fingerprint = order_fingerprint(session)

        if (
            before_order_fingerprint
            != EXPECTED_ORDER_FINGERPRINT
        ):
            raise RuntimeError(
                "Order history changed before applying."
            )

        dishes = {
            dish.id: dish
            for dish in session.query(Dish).all()
        }

        update_count = 0

        for dish_id, row in report_by_id.items():
            if not parse_bool(row["would_change"]):
                continue

            if parse_bool(row["protected_cart_item"]):
                raise RuntimeError(
                    f"Refusing to update protected dish {dish_id}."
                )

            dish = dishes[dish_id]

            for field in DISH_FIELDS:
                setattr(
                    dish,
                    field,
                    parse_value(
                        field,
                        row[f"proposed_{field}"],
                    ),
                )

            update_count += 1

        if update_count != len(proposed_updates):
            raise RuntimeError(
                "Update count differs from the validated CSV."
            )

        session.flush()

        # Verify every proposed dish value before commit.
        for dish_id, row in report_by_id.items():
            dish = dishes[dish_id]

            for field in DISH_FIELDS:
                expected = parse_value(
                    field,
                    row[f"proposed_{field}"],
                )

                actual = getattr(dish, field)

                if not same_value(actual, expected):
                    raise RuntimeError(
                        f"Post-update verification failed: "
                        f"dish {dish_id}, field {field}."
                    )

        # Verify all carts and all order history remain identical.
        after_protected = protected_snapshots(session)

        if before_protected != after_protected:
            raise RuntimeError(
                "Cart or order records changed unexpectedly."
            )

        after_order_fingerprint = order_fingerprint(session)

        if after_order_fingerprint != before_order_fingerprint:
            raise RuntimeError(
                "Order-item snapshot fingerprint changed."
            )

        session.commit()
        transaction_started = False

        print("\nDatabase transaction committed successfully.")
        

        print("\nAPPLY SUCCESSFUL.")
        print("Updated dish records:", update_count)
        print("Order history: preserved")
        print("Cart contents: preserved")
        print("Backup:", backup_path)

    except Exception:
        if session is not None:
            session.rollback()
        elif transaction_started:
            connection.rollback()

        print("\nAPPLY FAILED.")
        print("Transaction rolled back.")
        print("No partial catalogue update was committed.")
        print("Backup retained:", backup_path)
        raise

    finally:
        if session is not None:
            session.close()

        connection.close()


if __name__ == "__main__":
    run()
