from typing import Any, Optional

from miniorm.fields import Field


class ModelMeta(type):
    def __new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any]) -> type:
        cls = super().__new__(mcs, name, bases, namespace)
        if name == "Model":
            return cls

        fields: dict[str, Field] = {}
        pk_name: Optional[str] = None
        for attr_name, attr_val in namespace.items():
            if isinstance(attr_val, Field):
                fields[attr_name] = attr_val
                if attr_val.primary_key:
                    pk_name = attr_name

        cls._fields = fields
        cls._pk_name = pk_name or "id"
        if not hasattr(cls, "__table__") or not cls.__table__:
            cls.__table__ = f"{name.lower()}s"
        return cls


class Model(metaclass=ModelMeta):
    __table__: str = ""
    _fields: dict[str, Field] = {}
    _pk_name: str = "id"

    def __init__(self, **kwargs: Any) -> None:
        self._values: dict[str, Any] = {}
        self._dirty: set[str] = set()
        for field_name, field in self._fields.items():
            if field_name in kwargs:
                setattr(self, field_name, kwargs[field_name])
            else:
                self._values[field_name] = field.default

    @property
    def dirty_fields(self) -> set[str]:
        return set(self._dirty)

    def mark_clean(self) -> None:
        self._dirty.clear()

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Model":
        instance = cls.__new__(cls)
        instance._values = {}
        instance._dirty = set()
        for field_name, field in cls._fields.items():
            raw = row.get(field_name)
            instance._values[field_name] = field.from_db(raw)
        return instance

    @classmethod
    def create_table_sql(cls) -> str:
        col_defs = ", ".join(field.ddl() for field in cls._fields.values())
        return f"CREATE TABLE IF NOT EXISTS {cls.__table__} ({col_defs})"

    def to_dict(self) -> dict[str, Any]:
        return {name: self._values.get(name) for name in self._fields}
