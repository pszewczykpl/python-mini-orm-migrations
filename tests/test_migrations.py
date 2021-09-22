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
