import re
from typing import Any, Optional

_ALLOWED_OPS = {"=", "!=", "<", "<=", ">", ">=", "LIKE"}
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_identifier(name: str) -> str:
    if not _IDENT_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return name
