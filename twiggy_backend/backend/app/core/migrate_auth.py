
import sqlite3
from pathlib import Path

# Existing project SQLite database
DB_PATH = Path("twiggy.db")

NEW_COLUMNS = {
    "email": "VARCHAR",
    "password_hash": "VARCHAR",
    "is_active": "BOOLEAN NOT NULL DEFAULT 1",
    "email_verified": "BOOLEAN NOT NULL DEFAULT 0"
}


def migrate():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH.resolve()}"
        )

    connection = sqlite3.connect(DB_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("PRAGMA table_info(users)")
        existing_columns = {
            row[1] for row in cursor.fetchall()
        }

        if not existing_columns:
            raise RuntimeError(
                "Users table does not exist. Migration stopped."
            )

        for column_name, column_type in NEW_COLUMNS.items():
            if column_name not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE users ADD COLUMN "
                    f"{column_name} {column_type}"
                )
                print(f"Added column: {column_name}")
            else:
                print(f"Already exists: {column_name}")

        connection.commit()

        cursor.execute("PRAGMA table_info(users)")
        final_columns = [
            row[1] for row in cursor.fetchall()
        ]

        print("\nAuthentication migration completed.")
        print("Users table columns:")
        for column in final_columns:
            print(f"- {column}")

        cursor.execute("SELECT COUNT(*) FROM users")
        print(
            "\nExisting customer records:",
            cursor.fetchone()[0]
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    migrate()
