from database.database import get_db_connection
from datetime import datetime

# GET - Fetch all meeting user mappings
def get_meeting_user_mappings():

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT * FROM MeetingUserMapping")

        mappings = cursor.fetchall()

        return [dict(mapping) for mapping in mappings]

    finally:
        connection.close()


# GET - Fetch meeting user mapping by ID
def get_meeting_user_mapping_by_id(mapping_id: int):

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT * FROM MeetingUserMapping WHERE Idpk = ?",
            (mapping_id,)
        )

        mapping = cursor.fetchone()

        return dict(mapping) if mapping else None

    finally:
        connection.close()

# POST - Create a new meeting user mapping
def create_meeting_user_mapping(mappings, created_by):

    if not mappings:
        raise ValueError("At least one mapping must be provided")

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        current_time = datetime.now().isoformat()

        created_mapping_ids = []

        # Insert each mapping
        for mapping in mappings:

            cursor.execute("""
                INSERT INTO MeetingUserMapping (
                    MeetingId,
                    UserId,
                    IsActive,
                    CreatedBy,
                    CreatedOn,
                    ModifiedBy,
                    ModifiedOn
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                mapping.meeting_id,
                mapping.user_id,
                1,
                created_by,
                current_time,
                created_by,
                current_time
            ))

            created_mapping_ids.append(cursor.lastrowid)

        connection.commit()

        return {
            "message": "Meeting user mappings created successfully",
            "mapping_ids": created_mapping_ids
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# PUT - Update an existing meeting user mapping
def update_meeting_user_mapping(mapping_id, mapping, updated_by):

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        # Step 1: Fetch existing mapping
        cursor.execute("""
            SELECT *
            FROM MeetingUserMapping
            WHERE Idpk = ?
        """, (mapping_id,))

        existing_mapping = cursor.fetchone()

        if not existing_mapping:
            return None

        # Step 2: Get only fields provided by the user
        update_data = mapping.model_dump(
            exclude_unset=True,
            exclude_none=True
        )

        if not update_data:
            return {
                "message": "No fields provided for update"
            }

        # Step 3: Map Pydantic fields to database columns
        column_mapping = {
            "is_active": "IsActive"
        }

        update_fields = []
        values = []

        # Step 4: Generate dynamic UPDATE fields
        for field, value in update_data.items():

            column_name = column_mapping[field]

            update_fields.append(f"{column_name} = ?")

            values.append(value)

        # Step 5: Update metadata
        update_fields.append("ModifiedBy = ?")
        values.append(updated_by)

        update_fields.append("ModifiedOn = ?")
        values.append(datetime.now().isoformat())

        # Step 6: Add mapping ID
        values.append(mapping_id)

        # Step 7: Execute UPDATE query
        query = f"""
            UPDATE MeetingUserMapping
            SET {', '.join(update_fields)}
            WHERE Idpk = ?
        """

        cursor.execute(query, values)

        connection.commit()

        return {
            "message": "Meeting user mapping updated successfully"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# DELETE - Delete a meeting user mapping
def delete_meeting_user_mapping(mapping_id: int):

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM MeetingUserMapping
            WHERE Idpk = ?
        """, (mapping_id,))

        if cursor.rowcount == 0:
            return None

        connection.commit()

        return {
            "message": "Meeting user mapping deleted successfully",
            "mapping_id": mapping_id
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()