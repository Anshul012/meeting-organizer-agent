from datetime import datetime, timedelta, timezone
from datetime import date

# Indian timezone which +5 hourss 30 minutes from UTC
IST = timezone(timedelta(hours=5, minutes=30))

#if for the given data timezone information is not there then set the timezone to IST. 
# If timezone information is there then convert it to IST timezone.
def normalize_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=IST)
    return value.astimezone(IST)

# Helper function to validate the meeting times
def validate_meeting_times(
    start_time: datetime,
    end_time: datetime,
    *,
    require_future: bool = True
) -> tuple[datetime, datetime]:
    start_time = normalize_datetime(start_time)
    end_time = normalize_datetime(end_time)

    if require_future and start_time <= datetime.now(IST):
        raise ValueError("Meeting start time must be in the future.")

    if end_time <= start_time:
        raise ValueError("Meeting end time must be after start time.")

    return start_time, end_time


def now_iso() -> str:
    return datetime.now(IST).isoformat()


# Helper function to validate the meeting dates
def validate_date_range(
    start_date: date | None,
    end_date: date | None
) -> None:
    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date cannot be after end date")

# Helper function to format datetime values  
def format_meeting_date(value: datetime) -> str:
    return value.strftime("%d %B %Y")


def format_meeting_time(value: datetime) -> str:
    return value.strftime("%I:%M %p")
