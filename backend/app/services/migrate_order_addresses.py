
from sqlalchemy import inspect, text

from backend.app.core.database import engine

# Import models so the updated SQLAlchemy model definitions are loaded.
from backend.app.models.entities import Order, DeliveryAddress


def migrate_order_addresses():
    print("\nStarting order delivery address migration...")

    inspector = inspect(engine)

    if "orders" not in inspector.get_table_names():
        raise RuntimeError("Orders table does not exist. Migration stopped.")

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("orders")
    }

    with engine.begin() as connection:

        if "delivery_address_id" not in existing_columns:
            connection.execute(
                text("""
                    ALTER TABLE orders
                    ADD COLUMN delivery_address_id INTEGER
                    REFERENCES delivery_addresses(id)
                    ON DELETE SET NULL
                """)
            )
            print("Added delivery_address_id column.")
        else:
            print("delivery_address_id column already exists.")

        if "delivery_address_snapshot" not in existing_columns:
            connection.execute(
                text("""
                    ALTER TABLE orders
                    ADD COLUMN delivery_address_snapshot JSON
                """)
            )
            print("Added delivery_address_snapshot column.")
        else:
            print("delivery_address_snapshot column already exists.")

        order_count = connection.execute(
            text("SELECT COUNT(*) FROM orders")
        ).scalar()

        address_count = connection.execute(
            text("SELECT COUNT(*) FROM delivery_addresses")
        ).scalar()

    # Verify the final table structure.
    updated_inspector = inspect(engine)

    updated_columns = {
        column["name"]
        for column in updated_inspector.get_columns("orders")
    }

    required_columns = {
        "delivery_address_id",
        "delivery_address_snapshot"
    }

    if not required_columns.issubset(updated_columns):
        raise RuntimeError("Migration verification failed.")

    print("\nMigration completed successfully!")
    print("Existing orders preserved:", order_count)
    print("Saved delivery addresses:", address_count)
    print("New order columns verified:")
    print("- delivery_address_id")
    print("- delivery_address_snapshot")


if __name__ == "__main__":
    migrate_order_addresses()
