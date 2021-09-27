from pathlib import Path
import sqlite3
import tempfile
import unittest

from miniorm.migrations import (
    ChecksumMismatchError,
    Migration,
    MigrationError,
    MigrationRunner,
    load_migrations_from_dir,
)


class TestMigrations(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.runner = MigrationRunner(self.conn)

    def tearDown(self) -> None:
        self.conn.close()

    def test_up_down_and_checksum_drift(self) -> None:
        m1 = Migration(
            version="0001",
            name="create_items",
            up_sql="CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL);",
            down_sql="DROP TABLE items;",
        )
        m2 = Migration(
            version="0002",
            name="add_price",
            up_sql="ALTER TABLE items ADD COLUMN price INTEGER NOT NULL DEFAULT 0;",
            down_sql="SELECT 1;",
        )

        self.assertEqual(self.runner.migrate_up([m1, m2]), ["0001", "0002"])
        self.assertEqual(self.runner.migrate_up([m1, m2]), [])

        tampered = Migration(
            version="0001",
            name="create_items",
            up_sql="CREATE TABLE items (id INTEGER PRIMARY KEY, title TEXT NOT NULL);",
            down_sql="DROP TABLE items;",
        )
        with self.assertRaises(ChecksumMismatchError):
            self.runner.migrate_up([tampered, m2])

        self.assertEqual(self.runner.migrate_down([m1, m2], steps=2), ["0002", "0001"])
        self.assertEqual(self.runner.applied_versions(), [])

    def test_failed_migration_rolls_back_atomically(self) -> None:
        bad = Migration(
            version="0001",
            name="broken",
            up_sql="CREATE TABLE partial_ok (id INTEGER PRIMARY KEY); INVALID SQL HERE;",
            down_sql="DROP TABLE partial_ok;",
        )
        with self.assertRaises(MigrationError):
            self.runner.migrate_up([bad])

        self.assertEqual(self.runner.applied_versions(), [])
        tables = [
            r[0]
            for r in self.conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='partial_ok'"
            ).fetchall()
        ]
        self.assertEqual(tables, [])

    def test_load_migrations_from_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "0001_init.sql"
            p.write_text("-- up\nCREATE TABLE demo (id INTEGER PRIMARY KEY);\n-- down\nDROP TABLE demo;\n", encoding="utf-8")
            loaded = load_migrations_from_dir(Path(tmp))
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].version, "0001")
            self.assertEqual(loaded[0].name, "init")
            self.assertIn("CREATE TABLE demo", loaded[0].up_sql)
            self.assertIn("DROP TABLE demo", loaded[0].down_sql)


if __name__ == "__main__":
    unittest.main()
