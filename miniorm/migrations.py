from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sqlite3
from typing import Optional


class MigrationError(RuntimeError):
    pass


class ChecksumMismatchError(MigrationError):
    pass
