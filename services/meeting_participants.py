def normalize_participant_emails(emails):
    normalized_emails = [
        email.strip().lower()
        for email in (emails or [])
    ]

    if len(normalized_emails) != len(set(normalized_emails)):
        raise ValueError("Duplicate participants are not allowed")

    return normalized_emails


def resolve_participant_ids(cursor, participant_emails):
    if not participant_emails:
        return []

    placeholders = ",".join("?" for _ in participant_emails)
    cursor.execute(f"""
        SELECT Idpk, Email
        FROM Users
        WHERE LOWER(Email) IN ({placeholders})
        AND IsActive = 1
    """, tuple(participant_emails))

    email_to_id = {
        row["Email"].lower(): row["Idpk"]
        for row in cursor.fetchall()
    }

    missing_emails = set(participant_emails) - set(email_to_id)
    if missing_emails:
        raise ValueError(
            f"Invalid or inactive participant emails: "
            f"{sorted(missing_emails)}"
        )

    return [email_to_id[email] for email in participant_emails]
