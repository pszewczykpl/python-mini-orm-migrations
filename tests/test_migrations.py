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
