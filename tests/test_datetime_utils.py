import unittest
from datetime import date, datetime, timedelta, timezone

from core.datetime_utils import (
    IST,
    normalize_datetime,
    validate_date_range,
    validate_meeting_times
)


class MeetingDateTimeTests(unittest.TestCase):
    def test_normalizes_naive_and_aware_datetimes_to_ist(self):
        naive = datetime(2030, 1, 1, 12, 0)
        utc = datetime(2030, 1, 1, 6, 30, tzinfo=timezone.utc)

        self.assertEqual(normalize_datetime(naive), normalize_datetime(utc))
        self.assertEqual(normalize_datetime(naive).utcoffset(), IST.utcoffset(None))

    def test_rejects_mixed_timezone_ordering_after_normalization(self):
        future_start = datetime.now(IST) + timedelta(days=1)
        start_naive = future_start.replace(tzinfo=None)
        end_utc = (future_start + timedelta(hours=1)).astimezone(
            timezone.utc
        )

        start, end = validate_meeting_times(start_naive, end_utc)

        self.assertEqual(start.tzinfo, IST)
        self.assertEqual(end.tzinfo, IST)
        self.assertGreater(end, start)

    def test_allows_past_times_when_only_non_time_fields_change(self):
        start = datetime(2020, 1, 1, 10, 0)
        end = datetime(2020, 1, 1, 11, 0)

        normalized_start, normalized_end = validate_meeting_times(
            start,
            end,
            require_future=False
        )

        self.assertLess(normalized_start, datetime.now(IST))
        self.assertGreater(normalized_end, normalized_start)

    def test_rejects_reversed_date_filters(self):
        with self.assertRaisesRegex(ValueError, "Start date"):
            validate_date_range(date(2030, 1, 2), date(2030, 1, 1))


if __name__ == "__main__":
    unittest.main()