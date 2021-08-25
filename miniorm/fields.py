from typing import Any, Optional


class Field:
    sql_type: str = "TEXT"

    def __init__(
        self,
        *,
        primary_key: bool = False,
        nullable: bool = False,
        unique: bool = False,
        default: Optional[Any] = None,
    ) -> None:
        self.primary_key = primary_key
        self.nullable = nullable
        self.unique = unique
        self.default = default
        self.name: str = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: Optional[Any], owner: type) -> Any:
        if instance is None:
            return self
        return instance._values.get(self.name, self.default)

    def __set__(self, instance: Any, value: Any) -> None:
        validated = self.validate(value)
        old = instance._values.get(self.name, self.default)
        instance._values[self.name] = validated
        if hasattr(instance, "_dirty") and old != validated:
            instance._dirty.add(self.name)

    def validate(self, value: Any) -> Any:
        if value is None:
            if self.nullable or self.primary_key:
                return None
            raise ValueError(f"Field '{self.name}' cannot be None")
        return value
