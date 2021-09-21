import re
from typing import Any, Optional

_ALLOWED_OPS = {"=", "!=", "<", "<=", ">", ">=", "LIKE"}
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_identifier(name: str) -> str:
    if not _IDENT_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return name


class QueryBuilder:
    """Safe parameterized SELECT builder for SQLite."""

    def __init__(self, table: str) -> None:
        self._table = _validate_identifier(table)
        self._conditions: list[str] = []
        self._params: list[Any] = []
        self._order_by: Optional[str] = None
        self._limit: Optional[int] = None
        self._offset: Optional[int] = None

    def where(self, column: str, op: str, value: Any) -> "QueryBuilder":
        col = _validate_identifier(column)
        normalized_op = op.upper()
        if normalized_op not in _ALLOWED_OPS:
            raise ValueError(f"Unsupported SQL operator: {op}")
        self._conditions.append(f"{col} {normalized_op} ?")
        self._params.append(value)
        return self

    def order_by(self, column: str, desc: bool = False) -> "QueryBuilder":
        col = _validate_identifier(column)
        direction = "DESC" if desc else "ASC"
        self._order_by = f"{col} {direction}"
        return self

    def limit(self, count: int) -> "QueryBuilder":
        if count < 0:
            raise ValueError("limit must be non-negative")
        self._limit = count
        return self

    def offset(self, count: int) -> "QueryBuilder":
        if count < 0:
            raise ValueError("offset must be non-negative")
        self._offset = count
        return self

    def build(self) -> tuple[str, list[Any]]:
        sql = f"SELECT * FROM {self._table}"
        params = list(self._params)
        if self._conditions:
            sql += " WHERE " + " AND ".join(self._conditions)
        if self._order_by:
            sql += f" ORDER BY {self._order_by}"
        if self._limit is not None:
            sql += " LIMIT ?"
            params.append(self._limit)
        if self._offset is not None:
            sql += " OFFSET ?"
            params.append(self._offset)
        return sql, params
