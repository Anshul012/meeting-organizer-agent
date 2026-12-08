
from database.database import get_db_connection
from datetime import datetime

from core.datetime_utils import now_iso, validate_meeting_times
from services.meeting_participants import (
    normalize_participant_emails,
    resolve_participant_ids
)
from services.meeting_presenter import attach_meeting_people, get_active_user
from repositories.meeting_repository import find_attendee_conflicts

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

    # Normalize participant emails
    participant_emails = normalize_participant_emails(
        meeting.participants
    )

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        current_time = now_iso()

        # Validate organizer
        organizer = get_active_user(cursor, organizer_id)
        organizer_name = organizer["Name"]

        # Resolve participant emails into user IDs
        participant_ids = resolve_participant_ids(
            cursor,
            participant_emails
        )

        # Combine organizer and participants
        attendees = list(dict.fromkeys(
            [organizer_id] + participant_ids
        ))

        if find_attendee_conflicts(
            cursor,
            attendees,
            start_time.isoformat(),
            end_time.isoformat()
        ):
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

        start_time, end_time = validate_meeting_times(
            start_time,
            end_time,
            require_future=(
                "start_time" in update_data
                or "end_time" in update_data
            )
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

            participant_emails = normalize_participant_emails(
                update_data["participants"]
            )
            new_participant_ids = set(resolve_participant_ids(
                cursor,
                participant_emails
            ))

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

        conflicts = find_attendee_conflicts(
            cursor,
            new_attendees,
            start_time.isoformat(),
            end_time.isoformat(),
            exclude_meeting_id=meeting_id
        )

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

            if field == "start_time":
                value = start_time
            elif field == "end_time":
                value = end_time

            if isinstance(value, datetime):
                value = value.isoformat()

            values.append(value)

        # Step 10: Update meeting metadata
        if update_fields or "participants" in update_data:

            update_fields.append("ModifiedBy = ?")
            values.append(user_name)

            update_fields.append("ModifiedOn = ?")
            values.append(now_iso())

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
                    now_iso(),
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
                            now_iso(),
                            1 if attendee_id == user_id else 0,
                            mapping["Idpk"]
                        ))

                else:

                    # Insert new participant mapping
                    current_time = now_iso()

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

            current_time = now_iso()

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

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 1. Validate active user
        cursor.execute("""
            SELECT Idpk
            FROM Users
            WHERE Idpk = ?
            AND IsActive = 1
        """, (user_id,))

        user = cursor.fetchone()

        if not user:
            raise PermissionError("Invalid or inactive user")

        # 2. Fetch meeting organizer
        cursor.execute("""
            SELECT Idpk, ScheduledBy
            FROM Meetings
            WHERE Idpk = ?
            AND IsActive = 1
        """, (meeting_id,))

        meeting = cursor.fetchone()

        if not meeting:
            return None

        # 3. Check whether logged-in user is organizer
        if meeting["ScheduledBy"] != user_id:
            raise PermissionError(
                "Only the meeting organizer can delete this meeting"
            )

        # 4. Soft delete meeting
        cursor.execute("""
            UPDATE Meetings
            SET IsActive = 0,
                ModifiedBy = ?,
                ModifiedOn = ?
            WHERE Idpk = ?
            AND IsActive = 1
            AND ScheduledBy = ?
        """, (
            user_id,
            now_iso(),
            meeting_id,
            user_id
        ))

        conn.commit()

        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()
