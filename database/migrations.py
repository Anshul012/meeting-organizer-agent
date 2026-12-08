import sqlite3
from pathlib import Path

from core.config import DATABASE_PATH, PROJECT_ROOT


MIGRATIONS_DIRECTORY = PROJECT_ROOT / "migrations"


def _table_columns(connection, table_name):
    return {
        row["name"]
        for row in connection.execute(
            f'PRAGMA table_info("{table_name}")'
        ).fetchall()
    }


def _ensure_column(connection, table_name, column_name, definition):
    if column_name not in _table_columns(connection, table_name):
        connection.execute(
            f'ALTER TABLE "{table_name}" '
            f'ADD COLUMN "{column_name}" {definition}'
        )


def _migrate_legacy_meeting_table(connection):
    tables = {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "Meeting" not in tables or "Meetings" not in tables:
        return

    legacy_columns = _table_columns(connection, "Meeting")
    required = {
        "Idpk", "MeetingName", "StartTime", "EndTime",
        "ScheduledBy", "IsActive", "CreatedBy", "CreatedOn",
        "ModifiedBy", "ModifiedOn"
    }
    if not required.issubset(legacy_columns):
        return

    connection.execute("""
        INSERT OR IGNORE INTO Meetings (
            Idpk, MeetingName, StartTime, EndTime, ScheduledBy,
            IsActive, CreatedBy, CreatedOn, ModifiedBy, ModifiedOn,
            Description
        )
        SELECT Idpk, MeetingName, StartTime, EndTime, ScheduledBy,
               IsActive, CreatedBy, CreatedOn, ModifiedBy, ModifiedOn,
               NULL
        FROM Meeting
    """)


def _rebuild_legacy_mapping_table(connection):
    foreign_keys = connection.execute(
        'PRAGMA foreign_key_list("MeetingUserMapping")'
    ).fetchall()
    if not any(row["table"] == "Meeting" for row in foreign_keys):
        return

    columns = _table_columns(connection, "MeetingUserMapping")
    connection.commit()
    connection.execute("PRAGMA foreign_keys = OFF")
    connection.execute("ALTER TABLE MeetingUserMapping RENAME TO mapping_legacy")
    connection.execute("""
        CREATE TABLE MeetingUserMapping (
            Idpk INTEGER PRIMARY KEY AUTOINCREMENT,
            MeetingId INTEGER NOT NULL,
            UserId INTEGER NOT NULL,
            IsActive INTEGER NOT NULL DEFAULT 1,
            CreatedBy TEXT,
            CreatedOn DATETIME DEFAULT CURRENT_TIMESTAMP,
            ModifiedBy TEXT,
            ModifiedOn DATETIME,
            Status TEXT,
            IsOrganizer INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (MeetingId) REFERENCES Meetings(Idpk),
            FOREIGN KEY (UserId) REFERENCES Users(Idpk),
            UNIQUE (MeetingId, UserId)
        )
    """)

    target_columns = [
        "Idpk", "MeetingId", "UserId", "IsActive", "CreatedBy",
        "CreatedOn", "ModifiedBy", "ModifiedOn", "Status", "IsOrganizer"
    ]
    defaults = {
        "Idpk": "NULL",
        "MeetingId": "NULL",
        "UserId": "NULL",
        "IsActive": "1",
        "CreatedBy": "NULL",
        "CreatedOn": "CURRENT_TIMESTAMP",
        "ModifiedBy": "NULL",
        "ModifiedOn": "NULL",
        "Status": "NULL",
        "IsOrganizer": "0"
    }
    select_columns = [
        f'"{column}"' if column in columns else defaults[column]
        for column in target_columns
    ]
    connection.execute(
        "INSERT INTO MeetingUserMapping ("
        + ", ".join(f'"{column}"' for column in target_columns)
        + ") SELECT "
        + ", ".join(select_columns)
        + " FROM mapping_legacy"
    )
    connection.execute("DROP TABLE mapping_legacy")
    connection.execute("PRAGMA foreign_keys = ON")


def _rename_legacy_meeting_table(connection):
    tables = {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "Meeting" in tables and "Meetings" not in tables:
        connection.execute('ALTER TABLE "Meeting" RENAME TO "Meetings"')


def run_migrations(database_path=DATABASE_PATH):
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        for migration_path in sorted(MIGRATIONS_DIRECTORY.glob("*.sql")):
            version = migration_path.stem
            applied = connection.execute(
                "SELECT 1 FROM schema_migrations WHERE version = ?",
                (version,)
            ).fetchone()
            if applied:
                continue

            _rename_legacy_meeting_table(connection)
            connection.executescript(
                migration_path.read_text(encoding="utf-8")
            )

            _ensure_column(connection, "Users", "PasswordHash", "TEXT")
            _ensure_column(connection, "Meetings", "Description", "TEXT")
            _ensure_column(connection, "MeetingUserMapping", "Status", "TEXT")
            _ensure_column(
                connection,
                "MeetingUserMapping",
                "IsOrganizer",
                "INTEGER NOT NULL DEFAULT 0"
            )
            _migrate_legacy_meeting_table(connection)
            _rebuild_legacy_mapping_table(connection)
            connection.execute(
                "INSERT INTO schema_migrations (version) VALUES (?)",
                (version,)
            )
            connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
