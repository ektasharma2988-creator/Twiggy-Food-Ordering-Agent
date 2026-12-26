
from sqlalchemy import inspect, text

from backend.app.core.database import engine


MIGRATIONS = {
    "restaurants": {
        "phone": "VARCHAR DEFAULT ''",
        "image_url": "VARCHAR DEFAULT ''",
        "opening_time": "VARCHAR DEFAULT '09:00'",
        "closing_time": "VARCHAR DEFAULT '23:00'",
        "minimum_order": "FLOAT DEFAULT 0",
        "delivery_fee": "FLOAT DEFAULT 0",
        "latitude": "FLOAT",
        "longitude": "FLOAT",
        "tags": "JSON DEFAULT '[]'",
        "is_sample": "BOOLEAN DEFAULT 1",
    },
    "dishes": {
        "category": "VARCHAR DEFAULT 'Main Course'",
        "cuisine": "VARCHAR DEFAULT 'Indian'",
        "image_url": "VARCHAR DEFAULT ''",
        "ingredients": "JSON DEFAULT '[]'",
        "portion_size": "VARCHAR DEFAULT '1 serving'",
        "calories": "INTEGER DEFAULT 0",
        "protein_g": "FLOAT DEFAULT 0",
        "carbs_g": "FLOAT DEFAULT 0",
        "fat_g": "FLOAT DEFAULT 0",
        "customization_options": "JSON DEFAULT '[]'",
        "add_ons": "JSON DEFAULT '[]'",
        "is_sample": "BOOLEAN DEFAULT 1",
    }
}


def migrate_catalogue():
    print("\n===== TWIGGY CATALOGUE MIGRATION =====")

    with engine.begin() as connection:
        inspector = inspect(connection)
        existing_tables = inspector.get_table_names()

        for table_name, columns in MIGRATIONS.items():

            if table_name not in existing_tables:
                raise RuntimeError(
                    f"Required table does not exist: {table_name}"
                )

            existing_columns = {
                column["name"]
                for column in inspect(connection).get_columns(table_name)
            }

            for column_name, definition in columns.items():

                if column_name in existing_columns:
                    print(f"SKIPPED: {table_name}.{column_name} already exists")
                    continue

                statement = (
                    f"ALTER TABLE {table_name} "
                    f"ADD COLUMN {column_name} {definition}"
                )

                connection.execute(text(statement))

                print(f"ADDED: {table_name}.{column_name}")

    print("\nMigration completed successfully!")


if __name__ == "__main__":
    migrate_catalogue()
