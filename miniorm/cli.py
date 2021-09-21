import argparse
from pathlib import Path
import sqlite3
import sys
from typing import Optional

from miniorm.migrations import MigrationRunner, load_migrations_from_dir


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="miniorm SQLite migration runner")
    parser.add_argument("--db", required=True, help="Path to SQLite database file")
    parser.add_argument("--dir", required=True, help="Directory containing *.sql migrations")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="List applied and pending migrations")
    sub.add_parser("up", help="Apply all pending migrations")
    down_p = sub.add_parser("down", help="Rollback applied migrations")
    down_p.add_argument("--steps", type=int, default=1, help="Number of migrations to rollback")

    args = parser.parse_args(argv)
    migrations = load_migrations_from_dir(Path(args.dir))
    conn = sqlite3.connect(args.db)
    try:
        runner = MigrationRunner(conn)
        if args.command == "status":
            applied = set(runner.applied_versions())
            for mig in migrations:
                state = "APPLIED" if mig.version in applied else "PENDING"
                print(f"[{state}] {mig.version}_{mig.name}")
        elif args.command == "up":
            done = runner.migrate_up(migrations)
            print(f"Applied {len(done)} migration(s): {', '.join(done) or 'none'}")
        elif args.command == "down":
            reverted = runner.migrate_down(migrations, steps=args.steps)
            print(f"Reverted {len(reverted)} migration(s): {', '.join(reverted) or 'none'}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
