from database.database import database_session


def get_users():
    with database_session() as connection:
        rows = connection.execute("""
            SELECT Name, Email
            FROM Users
            ORDER BY Name COLLATE NOCASE, Email COLLATE NOCASE
        """).fetchall()

        return [
            {
                "name": row["Name"],
                "email": row["Email"]
            }
            for row in rows
        ]
