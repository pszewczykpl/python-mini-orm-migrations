from contextlib import contextmanager
import sqlite3
from typing import Any, Iterator, Optional, Type, TypeVar

from miniorm.model import Model
from miniorm.query import QueryBuilder

M = TypeVar("M", bound=Model)


class Session:
    """SQLite unit-of-work session with transaction management and CRUD helpers."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.conn.row_factory = sqlite3.Row

    @contextmanager
    def transaction(self) -> Iterator[None]:
        self.conn.execute("BEGIN")
        try:
            yield
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def create_table(self, model_cls: Type[Model]) -> None:
        self.conn.execute(model_cls.create_table_sql())
        self.conn.commit()

    def save(self, instance: M) -> M:
        pk_name = instance._pk_name
        pk_val = instance._values.get(pk_name)

        if pk_val is None:
            cols = [name for name in instance._fields if name != pk_name]
            placeholders = ", ".join("?" for _ in cols)
            values = [instance._fields[c].to_db(instance._values.get(c)) for c in cols]
            sql = f"INSERT INTO {instance.__table__} ({', '.join(cols)}) VALUES ({placeholders})"
            cur = self.conn.execute(sql, values)
            instance._values[pk_name] = cur.lastrowid
            instance.mark_clean()
            return instance

        dirty = [c for c in instance.dirty_fields if c != pk_name]
        if not dirty:
            return instance

        assignments = ", ".join(f"{c} = ?" for c in dirty)
        values = [instance._fields[c].to_db(instance._values.get(c)) for c in dirty]
        values.append(pk_val)
        sql = f"UPDATE {instance.__table__} SET {assignments} WHERE {pk_name} = ?"
        self.conn.execute(sql, values)
        instance.mark_clean()
        return instance

    def get(self, model_cls: Type[M], pk: Any) -> Optional[M]:
        sql = f"SELECT * FROM {model_cls.__table__} WHERE {model_cls._pk_name} = ?"
        row = self.conn.execute(sql, [pk]).fetchone()
        if row is None:
            return None
        return model_cls.from_row(dict(row))  # type: ignore[return-value]

    def delete(self, instance: Model) -> bool:
        pk_name = instance._pk_name
        pk_val = instance._values.get(pk_name)
        if pk_val is None:
            return False
        cur = self.conn.execute(f"DELETE FROM {instance.__table__} WHERE {pk_name} = ?", [pk_val])
        return cur.rowcount > 0

    def query(self, model_cls: Type[M], builder: Optional[QueryBuilder] = None) -> list[M]:
        qb = builder or QueryBuilder(model_cls.__table__)
        sql, params = qb.build()
        rows = self.conn.execute(sql, params).fetchall()
        return [model_cls.from_row(dict(r)) for r in rows]  # type: ignore[misc]
