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

    def to_db(self, value: Any) -> Any:
        return value

    def from_db(self, value: Any) -> Any:
        return value

    def ddl(self) -> str:
        parts = [self.name, self.sql_type]
        if self.primary_key:
            parts.append("PRIMARY KEY AUTOINCREMENT")
        else:
            if not self.nullable:
                parts.append("NOT NULL")
            if self.unique:
                parts.append("UNIQUE")
        return " ".join(parts)


class IntegerField(Field):
    sql_type = "INTEGER"

    def validate(self, value: Any) -> Optional[int]:
        value = super().validate(value)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"Field '{self.name}' expects int, got {type(value).__name__}")
        return value


class TextField(Field):
    sql_type = "TEXT"

    def validate(self, value: Any) -> Optional[str]:
        value = super().validate(value)
        if value is None:
            return None
        if not isinstance(value, str):
            raise TypeError(f"Field '{self.name}' expects str, got {type(value).__name__}")
        return value


class FloatField(Field):
    sql_type = "REAL"

    def validate(self, value: Any) -> Optional[float]:
        value = super().validate(value)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"Field '{self.name}' expects float, got {type(value).__name__}")
        return float(value)


class BooleanField(Field):
    sql_type = "INTEGER"

    def validate(self, value: Any) -> Optional[bool]:
        value = super().validate(value)
        if value is None:
            return None
        if not isinstance(value, bool):
            raise TypeError(f"Field '{self.name}' expects bool, got {type(value).__name__}")
        return value

    def to_db(self, value: Any) -> Optional[int]:
        return None if value is None else (1 if value else 0)

    def from_db(self, value: Any) -> Optional[bool]:
        return None if value is None else bool(value)
