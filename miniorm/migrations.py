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

    def verify_checksums(self, migrations: list[Migration]) -> None:
        applied = self.applied_map()
        for mig in migrations:
            if mig.version in applied and applied[mig.version] != mig.checksum:
                raise ChecksumMismatchError(
                    f"Checksum drift detected for migration {mig.version} ({mig.name})"
                )

    def migrate_up(self, migrations: list[Migration]) -> list[str]:
        self.verify_checksums(migrations)
        applied = self.applied_map()
        newly_applied: list[str] = []

        for mig in sorted(migrations, key=lambda m: m.version):
            if mig.version in applied:
                continue
            self.conn.execute("BEGIN")
            try:
                for stmt in _split_statements(mig.up_sql):
                    self.conn.execute(stmt)
                self.conn.execute(
                    "INSERT INTO schema_migrations (version, name, checksum, applied_at) VALUES (?, ?, ?, ?)",
                    [mig.version, mig.name, mig.checksum, datetime.now(timezone.utc).isoformat()],
                )
                self.conn.commit()
            except Exception as exc:
                self.conn.rollback()
                raise MigrationError(f"Failed applying migration {mig.version}: {exc}") from exc
            newly_applied.append(mig.version)

        return newly_applied

    def migrate_down(self, migrations: list[Migration], steps: int = 1) -> list[str]:
        if steps <= 0:
            return []
        self.verify_checksums(migrations)
        by_version = {m.version: m for m in migrations}
        applied = self.applied_versions()
        reverted: list[str] = []

        for version in reversed(applied[-steps:]):
            mig: Optional[Migration] = by_version.get(version)
            if mig is None:
                raise MigrationError(f"Cannot rollback unknown migration version {version}")
            self.conn.execute("BEGIN")
            try:
                for stmt in _split_statements(mig.down_sql):
                    self.conn.execute(stmt)
                self.conn.execute("DELETE FROM schema_migrations WHERE version = ?", [version])
                self.conn.commit()
            except Exception as exc:
                self.conn.rollback()
                raise MigrationError(f"Failed rolling back migration {mig.version}: {exc}") from exc
            reverted.append(version)

        return reverted
