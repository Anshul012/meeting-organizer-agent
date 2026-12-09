from database.migrations import run_migrations


def create_database():
    run_migrations()
    print("Database migrations applied successfully.")


if __name__ == "__main__":
    create_database()
