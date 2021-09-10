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
