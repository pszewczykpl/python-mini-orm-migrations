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
