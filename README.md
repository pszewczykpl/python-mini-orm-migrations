# python-mini-orm-migrations

Lightweight zero-dependency SQLite ORM and checksum-verified schema migration runner in Python 3.9.

## Features

- **Typed Field Descriptors** (`miniorm/fields.py`): `IntegerField`, `TextField`, `FloatField`, `BooleanField` with runtime type validation and SQLite DDL generation.
- **Dirty-Tracking Models & Session** (`miniorm/model.py`, `miniorm/session.py`): `Model` tracks modified columns so `Session.save()` only updates changed fields, with a `Session.transaction()` context manager.
- **Safe Parameterized QueryBuilder** (`miniorm/query.py`): strict SQL identifier validation plus bound parameters for `WHERE`, `ORDER BY`, `LIMIT`, and `OFFSET`.
- **Checksum-Verified Migrations** (`miniorm/migrations.py`, `miniorm/cli.py`): transactional up/down SQL migration runner storing SHA-256 checksums in `schema_migrations` to detect drift in previously applied migrations.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

With Docker:

```bash
docker build -t python-mini-orm-migrations .
docker run --rm python-mini-orm-migrations
```

## License

MIT (c) 2021 Piotr Szewczyk
