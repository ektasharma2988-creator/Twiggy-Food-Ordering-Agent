from sqlalchemy import inspect

from backend.app.core.database import Base, engine, SessionLocal

# Import all models so SQLAlchemy knows about their tables.
from backend.app.models.entities import (
    User,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderItem,
    DeliveryAddress,
)


def migrate_addresses():
    print("Starting delivery address migration...")

    # Creates missing tables only. It does not delete existing records
    # or modify existing table columns.
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    tables = inspector.get_table_names()

    if "delivery_addresses" not in tables:
        raise RuntimeError("Delivery addresses table was not created.")

    print("Delivery addresses table created successfully!")

    # Verify that existing application data is still present.
    db = SessionLocal()

    try:
        print("\nExisting database record counts:")
        print("Users:", db.query(User).count())
        print("Restaurants:", db.query(Restaurant).count())
        print("Dishes:", db.query(Dish).count())
        print("Carts:", db.query(Cart).count())
        print("Cart items:", db.query(CartItem).count())
        print("Orders:", db.query(Order).count())
        print("Order items:", db.query(OrderItem).count())
        print("Delivery addresses:", db.query(DeliveryAddress).count())

    finally:
        db.close()

    print("\nDelivery address migration completed successfully!")


if __name__ == "__main__":
    migrate_addresses()