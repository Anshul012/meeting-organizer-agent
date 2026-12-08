def find_attendee_conflicts(
    cursor,
    attendee_ids,
    start_time,
    end_time,
    exclude_meeting_id=None
):
    attendee_ids = list(attendee_ids)
    if not attendee_ids:
        return []

    placeholders = ",".join("?" for _ in attendee_ids)
    exclusion = ""
    if exclude_meeting_id is not None:
        exclusion = "AND m.Idpk <> ?"

    cursor.execute(f"""
        SELECT DISTINCT m.Idpk
        FROM Meetings m
        LEFT JOIN MeetingUserMapping mum
            ON m.Idpk = mum.MeetingId
            AND mum.IsActive = 1
        WHERE m.IsActive = 1
        {exclusion}
        AND m.StartTime < ?
        AND m.EndTime > ?
        AND (
            m.ScheduledBy IN ({placeholders})
            OR mum.UserId IN ({placeholders})
        )
    """, tuple(
        ([exclude_meeting_id] if exclude_meeting_id is not None else [])
        + [end_time, start_time]
        + attendee_ids
        + attendee_ids
    ))
    return cursor.fetchall()
