import os
import json
import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATABASE = PROJECT_ROOT / "twiggy.db"


def create_verified_backup(database_path: Path) -> tuple[Path, str]:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = database_path.parent / f"{database_path.stem}_pre_delivery_coverage_{timestamp}{database_path.suffix}"

    source = sqlite3.connect(database_path)
    source_had_coverage = bool(source.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='delivery_coverage'"
    ).fetchone())
    backup = sqlite3.connect(backup_path)
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()

    check = sqlite3.connect(backup_path)
    try:
        integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Backup integrity check failed: {integrity}")
        coverage = check.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='delivery_coverage'"
        ).fetchone()
        if coverage and not source_had_coverage:
            raise RuntimeError("Backup was created after the coverage migration")
    finally:
        check.close()

    digest = hashlib.sha256(backup_path.read_bytes()).hexdigest()
    return backup_path, digest


def migrate(database_path: Path = DEFAULT_DATABASE) -> dict:
    database_path = Path(database_path)
    if not database_path.exists():
        raise FileNotFoundError(database_path)

    backup_path, digest = create_verified_backup(database_path)

    connection = sqlite3.connect(database_path)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS delivery_coverage (
                id INTEGER PRIMARY KEY,
                postal_code VARCHAR(6) NOT NULL UNIQUE,
                city VARCHAR NOT NULL,
                state VARCHAR NOT NULL,
                estimated_delivery_minutes INTEGER NOT NULL DEFAULT 45,
                is_active BOOLEAN NOT NULL DEFAULT 1
            )
            """
        )
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_delivery_coverage_postal_code "
            "ON delivery_coverage (postal_code)"
        )

        coverage_file = PROJECT_ROOT / "backend" / "app" / "data" / "delivery_coverage_12_cities.json"
        coverage_defaults = json.loads(coverage_file.read_text(encoding="utf-8"))["coverage"]
        for area in coverage_defaults:
            pin = area["postal_code"]
            city = area["city"]
            state = area["state"]
            connection.execute(
                """
                INSERT OR IGNORE INTO delivery_coverage
                    (postal_code, city, state, estimated_delivery_minutes, is_active)
                VALUES (?, ?, ?, 45, 1)
                """,
                (pin, city, state),
            )
        connection.commit()
        count = connection.execute(
            "SELECT COUNT(*) FROM delivery_coverage"
        ).fetchone()[0]
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        return {
            "database": str(database_path),
            "backup": str(backup_path),
            "backup_sha256": digest,
            "coverage_rows": count,
            "integrity": integrity,
        }
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    print(migrate())
