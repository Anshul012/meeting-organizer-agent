# Calendar Scheduling Agent

## Project layout

- `api/`: FastAPI endpoints.
- `agents/`: LLM prompt, tool schemas, agent loop, and internal API client.
- `core/`: shared configuration, datetime helpers, and API error handling.
- `database/` and `migrations/`: SQLite access and versioned schema migrations.
- `repositories/`: reusable SQL queries.
- `services/`: business operations and meeting-related helpers.
- `schemas/`: request and response models.
- `dependencies/` and `utils/`: authentication and security helpers.
- `web/`: templates and static assets.
- `tests/`: automated unit tests.
- `calendar_schedular_agent.db`: local SQLite database.

The unused meeting-user-mapping API and its related files remain in their
existing locations.

## Setup and checks

Apply database migrations with:

```powershell
python -m database.database_setup
```

Run the unit tests with:

```powershell
python -m unittest discover -s tests
```
