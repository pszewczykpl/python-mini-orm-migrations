from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sqlite3
from typing import Optional


class MigrationError(RuntimeError):
    pass


class ChecksumMismatchError(MigrationError):
    pass


@dataclass(frozen=True)
class Migration:
    version: str
    name: str
    up_sql: str
    down_sql: str

    @property
    def checksum(self) -> str:
        payload = f"{self.version}:{self.name}:{self.up_sql.strip()}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()


def load_migrations_from_dir(directory: Path) -> list[Migration]:
    migrations: list[Migration] = []
    for path in sorted(directory.glob("*.sql")):
        stem = path.name.removesuffix(".sql")
        if "_" not in stem:
            raise MigrationError(f"Migration filename must be <version>_<name>.sql: {path.name}")
        version, name = stem.split("_", 1)
        content = path.read_text(encoding="utf-8")
        if "-- down" in content:
            up_part, down_part = content.split("-- down", 1)
        else:
            up_part, down_part = content, ""
        up_sql = up_part.strip().removeprefix("-- up").strip()
        down_sql = down_part.strip()
        migrations.append(Migration(version=version, name=name, up_sql=up_sql, down_sql=down_sql))
    return migrations


def _split_statements(sql: str) -> list[str]:
    return [stmt.strip() for stmt in sql.split(";") if stmt.strip()]


class MigrationRunner:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.row_factory = sqlite3.Row
        self._ensure_table()

    def _ensure_table(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                checksum TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def applied_map(self) -> dict[str, str]:
        rows = self.conn.execute(
            "SELECT version, checksum FROM schema_migrations ORDER BY version ASC"
        ).fetchall()
        return {str(r["version"]): str(r["checksum"]) for r in rows}

    def applied_versions(self) -> list[str]:
        return list(self.applied_map().keys())
