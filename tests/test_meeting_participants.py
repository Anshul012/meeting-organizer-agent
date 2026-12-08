import unittest

from services.meeting_participants import (
    normalize_participant_emails,
    resolve_participant_ids
)


class FakeCursor:
    def __init__(self, users):
        self.users = users
        self.query = None

    def execute(self, query, params):
        self.query = (query, params)

    def fetchall(self):
        requested = set(self.query[1])
        return [
            {"Email": email, "Idpk": user_id}
            for email, user_id in self.users.items()
            if email.lower() in requested
        ]


class MeetingParticipantsTests(unittest.TestCase):
    def test_normalizes_emails_and_rejects_duplicates(self):
        self.assertEqual(
            normalize_participant_emails([" Person@Example.com "]),
            ["person@example.com"]
        )
        with self.assertRaises(ValueError):
            normalize_participant_emails(
                ["Person@example.com", " person@EXAMPLE.com "]
            )

    def test_resolves_ids_in_requested_order(self):
        cursor = FakeCursor({
            "second@example.com": 2,
            "first@example.com": 1
        })

        result = resolve_participant_ids(
            cursor,
            ["first@example.com", "second@example.com"]
        )

        self.assertEqual(result, [1, 2])

    def test_reports_inactive_or_unknown_addresses(self):
        with self.assertRaisesRegex(ValueError, "missing@example.com"):
            resolve_participant_ids(
                FakeCursor({"active@example.com": 1}),
                ["missing@example.com"]
            )


if __name__ == "__main__":
    unittest.main()
