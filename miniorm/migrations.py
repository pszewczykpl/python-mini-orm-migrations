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
