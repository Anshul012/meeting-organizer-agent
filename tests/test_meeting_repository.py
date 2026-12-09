import sqlite3
import unittest

from repositories.meeting_repository import find_attendee_conflicts


class MeetingRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.executescript("""
            CREATE TABLE Meetings (
                Idpk INTEGER PRIMARY KEY,
                StartTime TEXT,
                EndTime TEXT,
                ScheduledBy INTEGER,
                IsActive INTEGER
            );
            CREATE TABLE MeetingUserMapping (
                MeetingId INTEGER,
                UserId INTEGER,
                IsActive INTEGER
            );
            INSERT INTO Meetings VALUES (
                1, '2030-01-01T10:00:00+05:30',
                '2030-01-01T11:00:00+05:30', 3, 1
            );
            INSERT INTO MeetingUserMapping VALUES (1, 7, 1);
        """)

    def tearDown(self):
        self.connection.close()

    def test_finds_attendee_overlap(self):
        conflicts = find_attendee_conflicts(
            self.connection.cursor(),
            [7],
            "2030-01-01T10:30:00+05:30",
            "2030-01-01T11:30:00+05:30"
        )

        self.assertEqual([row[0] for row in conflicts], [1])

    def test_excludes_meeting_being_updated(self):
        conflicts = find_attendee_conflicts(
            self.connection.cursor(),
            [7],
            "2030-01-01T10:30:00+05:30",
            "2030-01-01T11:30:00+05:30",
            exclude_meeting_id=1
        )

        self.assertEqual(conflicts, [])


if __name__ == "__main__":
    unittest.main()
