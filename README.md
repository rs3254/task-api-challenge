# Task Management API

A small in-memory task management API built with FastAPI + Pydantic.

## Setup

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
```

## Run the tests

```bash
pytest
```

All tests are self-contained (in-memory store, reset between tests via an
autouse fixture) — no setup beyond installing dependencies.

## Run the API

```bash
uvicorn task_api.main:app --reload
```

Then visit `http://127.0.0.1:8000/docs` for interactive API docs.

## Endpoints

| Method | Path          | Description                          |
|--------|---------------|---------------------------------------|
| POST   | `/tasks`      | Create a task                         |
| GET    | `/tasks`      | List tasks, optional `?status=` filter|
| PATCH  | `/tasks/{id}` | Update a task's `title` and/or `status` |

A task has: `id` (UUID), `title` (str), `status` (`todo` \| `in_progress` \| `done`), `created_at` (UTC timestamp).

See `NOTES.md` for design trade-offs and what's deliberately out of scope.
