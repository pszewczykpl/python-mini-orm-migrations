import sqlite3
import unittest

from miniorm import BooleanField, IntegerField, Model, QueryBuilder, Session, TextField


class User(Model):
    __table__ = "users"
    id = IntegerField(primary_key=True)
    email = TextField(unique=True)
    age = IntegerField(default=18)
    active = BooleanField(default=True)


class TestMiniOrm(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.session = Session(self.conn)
        self.session.create_table(User)

    def tearDown(self) -> None:
        self.conn.close()

    def test_crud_and_dirty_tracking(self) -> None:
        user = User(email="alice@example.com", age=30, active=False)
        self.session.save(user)
        self.assertIsNotNone(user.id)
        self.assertEqual(user.dirty_fields, set())

        user.age = 31
        self.assertEqual(user.dirty_fields, {"age"})
        self.session.save(user)
        self.assertEqual(user.dirty_fields, set())

        loaded = self.session.get(User, user.id)
        self.assertIsNotNone(loaded)
        assert loaded is not None
        self.assertEqual(loaded.age, 31)
        self.assertIs(loaded.active, False)

        self.assertTrue(self.session.delete(loaded))
        self.assertIsNone(self.session.get(User, user.id))

    def test_query_builder_and_identifier_validation(self) -> None:
        self.session.save(User(email="a@example.com", age=20))
        self.session.save(User(email="b@example.com", age=35))
        self.session.save(User(email="c@example.com", age=28))

        qb = QueryBuilder("users").where("age", ">=", 25).order_by("age", desc=True).limit(2)
        results = self.session.query(User, qb)
        self.assertEqual([u.email for u in results], ["b@example.com", "c@example.com"])

        with self.assertRaises(ValueError):
            QueryBuilder("users; DROP TABLE users")

    def test_transaction_rolls_back_on_error(self) -> None:
        with self.assertRaises(RuntimeError):
            with self.session.transaction():
                self.session.save(User(email="temp@example.com", age=22))
                raise RuntimeError("boom")

        self.assertEqual(self.session.query(User), [])


if __name__ == "__main__":
    unittest.main()
