
from database.database import get_db_connection
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))

# Helper: Get active user details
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

# Helper - Retrive the participants for the get call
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

    mappings = cursor.fetchall()

    people_by_meeting = {}

    for row in mappings:

        meeting_id = row["MeetingId"]

        person = {
            "user_id": row["UserId"],
            "name": row["Name"],
            "email": row["Email"]
        }

        if meeting_id not in people_by_meeting:
            people_by_meeting[meeting_id] = {
                "organizer": None,
                "participants": []
            }

        if row["IsOrganizer"]:
            people_by_meeting[meeting_id]["organizer"] = person
        else:
            people_by_meeting[meeting_id]["participants"].append(person)

    # Attach people to each meeting
    for meeting in meetings:

        meeting_id = meeting["Idpk"]

        people = people_by_meeting.get(
            meeting_id,
            {
                "organizer": None,
                "participants": []
            }
        )

        # Fallback for older meetings without organizer mapping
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


# Helper - Data Validations

def validate_meeting_times(start_time, end_time):

    # Treat timezone-naive datetimes as IST
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=IST)
    else:
        start_time = start_time.astimezone(IST)

    if end_time.tzinfo is None:
        end_time = end_time.replace(tzinfo=IST)
    else:
        end_time = end_time.astimezone(IST)

    # Get current IST time
    current_time = datetime.now(IST)

    # Validate start time
    if start_time <= current_time:
        raise ValueError("Meeting start time must be in the future.")

    # Validate end time
    if end_time <= start_time:
        raise ValueError("Meeting end time must be after start time.")

    return start_time, end_time

# GET - Fetch meetings accessible to the logged-in user


def get_meetings(user_id, start_date=None, end_date=None):

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        query = """
            SELECT m.*
            FROM Meetings m
            WHERE m.IsActive = 1
            AND (
                m.ScheduledBy = ?
                OR EXISTS (
                    SELECT 1
                    FROM MeetingUserMapping mum
                    WHERE mum.MeetingId = m.Idpk
                    AND mum.UserId = ?
                    AND mum.IsActive = 1
                )
            )
        """

        params = [user_id, user_id]

        if start_date:
            query += " AND DATE(m.StartTime) >= DATE(?)"
            params.append(start_date.isoformat())

        if end_date:
            query += " AND DATE(m.StartTime) <= DATE(?)"
            params.append(end_date.isoformat())

        query += " ORDER BY m.StartTime DESC"

        cursor.execute(query, tuple(params))

        meetings = [dict(row) for row in cursor.fetchall()]

        return attach_meeting_people(cursor, meetings)

    finally:
        connection.close()
    


# GET - Fetch meeting by ID

def get_meeting_by_id(meeting_id, user_id):

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT m.*
            FROM Meetings m
            WHERE m.Idpk = ?
            AND m.IsActive = 1
            AND (
                m.ScheduledBy = ?
                OR EXISTS (
                    SELECT 1
                    FROM MeetingUserMapping mum
                    WHERE mum.MeetingId = m.Idpk
                    AND mum.UserId = ?
                    AND mum.IsActive = 1
                )
            )
        """, (meeting_id, user_id, user_id))

        row = cursor.fetchone()

        if not row:
            return None

        meetings = [dict(row)]

        result = attach_meeting_people(cursor, meetings)

        return result[0]

    finally:
        connection.close()



# POST - Create a new meeting
def create_meeting(meeting, organizer_id):

    start_time, end_time = validate_meeting_times(
        meeting.start_time,
        meeting.end_time
    )

    if meeting.end_time <= meeting.start_time:
        raise ValueError("End time must be after start time")

    # Normalize participant emails
    participant_emails = [
        email.strip().lower()
        for email in (meeting.participants or [])
    ]

    # Check duplicate emails
    if len(participant_emails) != len(set(participant_emails)):
        raise ValueError("Duplicate participants are not allowed")

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        current_time = datetime.now().isoformat()

        # Validate organizer
        organizer = get_active_user(cursor, organizer_id)
        organizer_name = organizer["Name"]

        # Resolve participant emails into user IDs
        if participant_emails:

            placeholders = ",".join("?" for _ in participant_emails)

            cursor.execute(f"""
                SELECT Idpk, Email
                FROM Users
                WHERE LOWER(Email) IN ({placeholders})
                AND IsActive = 1
            """, tuple(participant_emails))

            user_records = cursor.fetchall()

            email_to_id = {
                record["Email"].lower(): record["Idpk"]
                for record in user_records
            }

            missing_emails = set(participant_emails) - set(email_to_id)

            if missing_emails:
                raise ValueError(
                    f"Invalid or inactive participant emails: "
                    f"{list(missing_emails)}"
                )

            participant_ids = [
                email_to_id[email]
                for email in participant_emails
            ]

        else:
            participant_ids = []

        # Combine organizer and participants
        attendees = list(dict.fromkeys(
            [organizer_id] + participant_ids
        ))

        # Check scheduling conflicts
        placeholders = ",".join("?" for _ in attendees)

        cursor.execute(f"""
            SELECT DISTINCT m.Idpk
            FROM Meetings m
            LEFT JOIN MeetingUserMapping mum
                ON m.Idpk = mum.MeetingId
                AND mum.IsActive = 1
            WHERE m.IsActive = 1
            AND m.StartTime < ?
            AND m.EndTime > ?
            AND (
                m.ScheduledBy IN ({placeholders})
                OR mum.UserId IN ({placeholders})
            )
        """, (
            meeting.end_time.isoformat(),
            meeting.start_time.isoformat(),
            *attendees,
            *attendees
        ))

        if cursor.fetchall():
            raise ValueError(
                "One or more attendees already have a meeting "
                "scheduled during this time"
            )

        # Insert meeting
        cursor.execute("""
            INSERT INTO Meetings (
                MeetingName,
                StartTime,
                EndTime,
                ScheduledBy,
                IsActive,
                CreatedBy,
                CreatedOn,
                ModifiedBy,
                ModifiedOn,
                Description
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            meeting.meeting_name,
            start_time.isoformat(),
            end_time.isoformat(),
            organizer_id,
            1,
            organizer_name,
            current_time,
            organizer_name,
            current_time,
            meeting.description
        ))

        meeting_id = cursor.lastrowid

        # Insert meeting attendees
        mapping_data = []

        for user_id in attendees:

            is_organizer = 1 if user_id == organizer_id else 0

            mapping_data.append((
                meeting_id,
                user_id,
                1,
                organizer_name,
                current_time,
                organizer_name,
                current_time,
                is_organizer
            ))

        cursor.executemany("""
            INSERT INTO MeetingUserMapping (
                MeetingId,
                UserId,
                IsActive,
                CreatedBy,
                CreatedOn,
                ModifiedBy,
                ModifiedOn,
                IsOrganizer
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, mapping_data)

        connection.commit()

        return {
            "message": "Meeting created successfully",
            "meeting_id": meeting_id,
            "attendees": attendees
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# PUT - Update a meeting
def update_meeting(meeting_id, meeting, user_id):

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        # Step 1: Validate authenticated user
        cursor.execute("""
            SELECT Idpk, Name
            FROM Users
            WHERE Idpk = ?
            AND IsActive = 1
        """, (user_id,))

        user = cursor.fetchone()

        if not user:
            raise ValueError("User does not exist or is inactive")

        user_name = user["Name"]

        # Step 2: Fetch existing meeting
        cursor.execute("""
            SELECT *
            FROM Meetings
            WHERE Idpk = ?
            AND IsActive = 1
        """, (meeting_id,))

        existing_meeting = cursor.fetchone()

        if not existing_meeting:
            return None

        existing_meeting = dict(existing_meeting)

        # Step 3: Validate organizer ownership
        if existing_meeting["ScheduledBy"] != user_id:
            raise PermissionError(
                "You are not authorized to update this meeting"
            )

        # Step 4: Get provided fields
        update_data = meeting.model_dump(exclude_unset=True)

        if not update_data:
            return {
                "message": "No fields provided for update"
            }

        # Step 5: Validate meeting timings
        start_time = update_data.get(
            "start_time",
            datetime.fromisoformat(existing_meeting["StartTime"])
        )

        end_time = update_data.get(
            "end_time",
            datetime.fromisoformat(existing_meeting["EndTime"])
        )

        if end_time <= start_time:
            raise ValueError(
                "End time must be after start time"
            )

        # Step 6: Fetch existing active attendees
        cursor.execute("""
            SELECT UserId
            FROM MeetingUserMapping
            WHERE MeetingId = ?
            AND IsActive = 1
        """, (meeting_id,))

        existing_attendees = {
            row["UserId"]
            for row in cursor.fetchall()
        }

        # Ensure organizer is included
        existing_attendees.add(user_id)

        # Step 7: Resolve new participants if provided
        if "participants" in update_data:

            participant_emails = [
                email.strip().lower()
                for email in (update_data["participants"] or [])
            ]

            # Check duplicate emails
            if len(participant_emails) != len(set(participant_emails)):
                raise ValueError(
                    "Duplicate participants are not allowed"
                )

            # Fetch participant IDs
            if participant_emails:

                placeholders = ",".join(
                    "?" for _ in participant_emails
                )

                cursor.execute(f"""
                    SELECT Idpk, Email
                    FROM Users
                    WHERE LOWER(Email) IN ({placeholders})
                    AND IsActive = 1
                """, tuple(participant_emails))

                user_records = cursor.fetchall()

                email_to_id = {
                    row["Email"].lower(): row["Idpk"]
                    for row in user_records
                }

                missing_emails = (
                    set(participant_emails) - set(email_to_id)
                )

                if missing_emails:
                    raise ValueError(
                        f"Invalid or inactive participant emails: "
                        f"{list(missing_emails)}"
                    )

                new_participant_ids = set(
                    email_to_id[email]
                    for email in participant_emails
                )

            else:
                new_participant_ids = set()

            # Remove organizer from participant list
            new_participant_ids.discard(user_id)

            # Final attendee list
            new_attendees = (
                new_participant_ids | {user_id}
            )

        else:
            # Participants were not provided.
            # Keep existing attendees.
            new_attendees = existing_attendees

        # Step 8: Check scheduling conflicts
        placeholders = ",".join(
            "?" for _ in new_attendees
        )

        cursor.execute(f"""
            SELECT DISTINCT m.Idpk
            FROM Meetings m
            LEFT JOIN MeetingUserMapping mum
                ON m.Idpk = mum.MeetingId
                AND mum.IsActive = 1
            WHERE m.IsActive = 1
            AND m.Idpk <> ?
            AND m.StartTime < ?
            AND m.EndTime > ?
            AND (
                m.ScheduledBy IN ({placeholders})
                OR mum.UserId IN ({placeholders})
            )
        """, (
            meeting_id,
            end_time.isoformat(),
            start_time.isoformat(),
            *new_attendees,
            *new_attendees
        ))

        conflicts = cursor.fetchall()

        if conflicts:
            raise ValueError(
                "One or more attendees already have another "
                "meeting scheduled during this time"
            )

        # Step 9: Update meeting details
        column_mapping = {
            "meeting_name": "MeetingName",
            "start_time": "StartTime",
            "end_time": "EndTime",
            "description": "Description"
        }

        update_fields = []
        values = []

        for field, value in update_data.items():

            # Participants are handled separately
            if field == "participants":
                continue

            if field not in column_mapping:
                raise ValueError(
                    f"Invalid update field: {field}"
                )

            column_name = column_mapping[field]

            update_fields.append(f"{column_name} = ?")

            if isinstance(value, datetime):
                value = value.isoformat()

            values.append(value)

        # Step 10: Update meeting metadata
        if update_fields or "participants" in update_data:

            update_fields.append("ModifiedBy = ?")
            values.append(user_name)

            update_fields.append("ModifiedOn = ?")
            values.append(datetime.now().isoformat())

            values.append(meeting_id)

            query = f"""
                UPDATE Meetings
                SET {', '.join(update_fields)}
                WHERE Idpk = ?
                AND IsActive = 1
            """

            cursor.execute(query, values)

        # Step 11: Update meeting participant mappings
        if "participants" in update_data:

            # Deactivate removed participants
            removed_attendees = (
                existing_attendees - new_attendees
            )

            for attendee_id in removed_attendees:

                cursor.execute("""
                    UPDATE MeetingUserMapping
                    SET IsActive = 0,
                        ModifiedBy = ?,
                        ModifiedOn = ?
                    WHERE MeetingId = ?
                    AND UserId = ?
                    AND IsActive = 1
                """, (
                    user_name,
                    datetime.now().isoformat(),
                    meeting_id,
                    attendee_id
                ))

            # Add or reactivate participants
            for attendee_id in new_attendees:

                cursor.execute("""
                    SELECT Idpk, IsActive
                    FROM MeetingUserMapping
                    WHERE MeetingId = ?
                    AND UserId = ?
                """, (meeting_id, attendee_id))

                mapping = cursor.fetchone()

                if mapping:

                    # Reactivate existing inactive mapping
                    if not mapping["IsActive"]:

                        cursor.execute("""
                            UPDATE MeetingUserMapping
                            SET IsActive = 1,
                                ModifiedBy = ?,
                                ModifiedOn = ?,
                                IsOrganizer = ?
                            WHERE Idpk = ?
                        """, (
                            user_name,
                            datetime.now().isoformat(),
                            1 if attendee_id == user_id else 0,
                            mapping["Idpk"]
                        ))

                else:

                    # Insert new participant mapping
                    current_time = datetime.now().isoformat()

                    cursor.execute("""
                        INSERT INTO MeetingUserMapping (
                            MeetingId,
                            UserId,
                            IsActive,
                            CreatedBy,
                            CreatedOn,
                            ModifiedBy,
                            ModifiedOn,
                            IsOrganizer
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        meeting_id,
                        attendee_id,
                        1,
                        user_name,
                        current_time,
                        user_name,
                        current_time,
                        1 if attendee_id == user_id else 0
                    ))

        
            # Ensure organizer mapping always exists and is active

            current_time = datetime.now().isoformat()

            cursor.execute("""
                SELECT Idpk, IsActive
                FROM MeetingUserMapping
                WHERE MeetingId = ?
                AND UserId = ?
            """, (meeting_id, user_id))

            organizer_mapping = cursor.fetchone()

            if organizer_mapping:

                cursor.execute("""
                    UPDATE MeetingUserMapping
                    SET IsActive = 1,
                        IsOrganizer = 1,
                        ModifiedBy = ?,
                        ModifiedOn = ?
                    WHERE Idpk = ?
                """, (
                    user_name,
                    current_time,
                    organizer_mapping["Idpk"]
                ))

            else:

                cursor.execute("""
                    INSERT INTO MeetingUserMapping (
                        MeetingId,
                        UserId,
                        IsActive,
                        CreatedBy,
                        CreatedOn,
                        ModifiedBy,
                        ModifiedOn,
                        IsOrganizer
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    meeting_id,
                    user_id,
                    1,
                    user_name,
                    current_time,
                    user_name,
                    current_time,
                    1
                ))


        # Step 12: Commit transaction
        connection.commit()

        return {
            "message": "Meeting updated successfully",
            "meeting_id": meeting_id,
            "attendees": list(new_attendees)
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



# DELETE - Soft delete a meeting
def delete_meeting(meeting_id, user_id):

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        # Step 1: Validate authenticated user
        user = get_active_user(cursor, user_id)
        user_name = user["Name"]

        # Step 2: Fetch meeting
        cursor.execute("""
            SELECT Idpk, ScheduledBy
            FROM Meetings
            WHERE Idpk = ?
            AND IsActive = 1
        """, (meeting_id,))

        meeting = cursor.fetchone()

        if not meeting:
            return None

        # Step 3: Validate ownership
        if meeting["ScheduledBy"] != user_id:
            raise PermissionError(
                "You are not authorized to delete this meeting"
            )

        # Step 4: Soft delete
        cursor.execute("""
            UPDATE Meetings
            SET IsActive = 0,
                ModifiedBy = ?,
                ModifiedOn = ?
            WHERE Idpk = ?
            AND IsActive = 1
        """, (
            user_name,
            datetime.now().isoformat(),
            meeting_id
        ))

        connection.commit()

        return {
            "message": "Meeting deleted successfully",
            "meeting_id": meeting_id
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
