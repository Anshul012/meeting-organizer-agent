def get_active_user(cursor, user_id):
    cursor.execute("""
        SELECT Idpk, Name
        FROM Users
        WHERE Idpk = ?
        AND IsActive = 1
    """, (user_id,))

    user = cursor.fetchone()
    if not user:
        raise ValueError("User does not exist or is inactive")

    return dict(user)


def attach_meeting_people(cursor, meetings):
    if not meetings:
        return meetings

    meeting_ids = [meeting["Idpk"] for meeting in meetings]
    placeholders = ",".join("?" for _ in meeting_ids)

    cursor.execute(f"""
        SELECT
            mum.MeetingId,
            mum.UserId,
            mum.IsOrganizer,
            u.Name,
            u.Email
        FROM MeetingUserMapping mum
        INNER JOIN Users u
            ON u.Idpk = mum.UserId
        WHERE mum.MeetingId IN ({placeholders})
        AND mum.IsActive = 1
        ORDER BY mum.IsOrganizer DESC, u.Name
    """, tuple(meeting_ids))

    people_by_meeting = {}
    for row in cursor.fetchall():
        person = {
            "user_id": row["UserId"],
            "name": row["Name"],
            "email": row["Email"]
        }
        people = people_by_meeting.setdefault(
            row["MeetingId"],
            {"organizer": None, "participants": []}
        )

        if row["IsOrganizer"]:
            people["organizer"] = person
        else:
            people["participants"].append(person)

    for meeting in meetings:
        people = people_by_meeting.get(
            meeting["Idpk"],
            {"organizer": None, "participants": []}
        )

        if people["organizer"] is None:
            cursor.execute("""
                SELECT Idpk, Name, Email
                FROM Users
                WHERE Idpk = ?
            """, (meeting["ScheduledBy"],))
            organizer = cursor.fetchone()
            if organizer:
                people["organizer"] = {
                    "user_id": organizer["Idpk"],
                    "name": organizer["Name"],
                    "email": organizer["Email"]
                }

        meeting["organizer"] = people["organizer"]
        meeting["participants"] = people["participants"]

    return meetings
