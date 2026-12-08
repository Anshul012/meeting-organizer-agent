import sqlite3
import tempfile
import unittest
from pathlib import Path

from database.migrations import run_migrations


class DatabaseMigrationTests(unittest.TestCase):
    def test_creates_runtime_schema(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "test.db"
            run_migrations(database_path)

            connection = sqlite3.connect(database_path)
            try:
                tables = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                self.assertTrue(
                    {"Users", "Meetings", "MeetingUserMapping"}
                    .issubset(tables)
                )
                user_columns = {
                    row[1] for row in connection.execute(
                        "PRAGMA table_info(Users)"
                    )
                }
                self.assertIn("PasswordHash", user_columns)
            finally:
                connection.close()

    def test_renames_legacy_meeting_table_and_preserves_rows(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = Path(temporary_directory) / "legacy.db"
            connection = sqlite3.connect(database_path)
            connection.executescript("""
                PRAGMA foreign_keys = ON;
                CREATE TABLE Users (
                    Idpk INTEGER PRIMARY KEY,
                    Name TEXT NOT NULL,
                    Email TEXT NOT NULL UNIQUE,
                    IsActive INTEGER DEFAULT 1
                );
                CREATE TABLE Meeting (
                    Idpk INTEGER PRIMARY KEY,
                    MeetingName TEXT NOT NULL,
                    StartTime DATETIME NOT NULL,
                    EndTime DATETIME NOT NULL,
                    ScheduledBy INTEGER,
                    IsActive INTEGER DEFAULT 1,
                    CreatedBy TEXT,
                    CreatedOn DATETIME,
                    ModifiedBy TEXT,
                    ModifiedOn DATETIME
                );
                CREATE TABLE MeetingUserMapping (
                    Idpk INTEGER PRIMARY KEY,
                    MeetingId INTEGER NOT NULL REFERENCES Meeting(Idpk),
                    UserId INTEGER NOT NULL REFERENCES Users(Idpk),
                    IsActive INTEGER DEFAULT 1
                );
                INSERT INTO Users VALUES (1, 'Organizer', 'user@example.com', 1);
                INSERT INTO Meeting VALUES (
                    5, 'Legacy', '2030-01-01T10:00:00+05:30',
                    '2030-01-01T11:00:00+05:30', 1, 1, 'Organizer',
                    '2029-01-01', NULL, NULL
                );
                INSERT INTO MeetingUserMapping VALUES (8, 5, 1, 1);
            """)
            connection.commit()
            connection.close()

            run_migrations(database_path)

            connection = sqlite3.connect(database_path)
            try:
                self.assertEqual(
                    connection.execute(
                        "SELECT MeetingName FROM Meetings WHERE Idpk=5"
                    ).fetchone()[0],
                    "Legacy"
                )
                foreign_key_tables = {
                    row[2]
                    for row in connection.execute(
                        "PRAGMA foreign_key_list(MeetingUserMapping)"
                    )
                }
                self.assertIn("Meetings", foreign_key_tables)
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main()
