import sqlite3
import unittest

from miniorm import BooleanField, IntegerField, Model, QueryBuilder, Session, TextField


class User(Model):
    __table__ = "users"
    id = IntegerField(primary_key=True)
    email = TextField(unique=True)
    age = IntegerField(default=18)
    active = BooleanField(default=True)
