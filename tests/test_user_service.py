import sqlite3
import unittest
from contextlib import contextmanager
from unittest.mock import patch

from services.user_service import get_users


class UserServiceTests(unittest.TestCase):
    def test_returns_all_users_with_only_name_and_email(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        connection.executescript("""
            CREATE TABLE Users (
                Idpk INTEGER PRIMARY KEY,
                Name TEXT,
                Email TEXT,
                IsActive INTEGER
            );
            INSERT INTO Users VALUES (1, 'Zed', 'zed@example.com', 1);
            INSERT INTO Users VALUES (2, 'Amy', 'amy@example.com', 0);
        """)

        @contextmanager
        def fake_database_session():
            yield connection

        try:
            with patch(
                "services.user_service.database_session",
                fake_database_session
            ):
                users = get_users()
        finally:
            connection.close()

        self.assertEqual(
            users,
            [
                {"name": "Amy", "email": "amy@example.com"},
                {"name": "Zed", "email": "zed@example.com"}
            ]
        )


if __name__ == "__main__":
    unittest.main()
