# Phase 1 requirements: Skeleton

This spec covers part 1b. Part 1a (Constitution) is merged, and its results are `mission.md`, `tech-stack.md`, `roadmap.md` and `CLAUDE.md`.

## Goal

FastAPI, React and PostgreSQL run locally and work together. A health endpoint proves it, one page shows it, and GitHub Actions checks every pull request.

## In scope

- Python and Node rules in `.gitignore`, before any code or install
- A minimal FastAPI app in `backend/` with a PostgreSQL connection
- The health endpoint and its tests
- A minimal React app in `frontend/` with one page that shows whether the API and database are working
- `.env.example` files for the backend and frontend
- A GitHub Actions workflow for pull requests
- A README with run instructions, and the real commands in `CLAUDE.md`

## Out of scope

- Tables, models, seed data and Alembic
- Login and protected routes
- React Router and Zustand, which are installed in the first part that needs them
- Linting and end-to-end tests
- Deployment

## Decisions

### API

- Every API endpoint, in every phase, is under the `/api` prefix.
- `GET /api/health` runs a simple query on the database and needs no login.

| Situation | Status code | Body |
|---|---|---|
| The database answers | 200 | `{"status": "ok", "database": "ok"}` |
| The database does not answer | 503 | `{"status": "error", "database": "unavailable"}` |

- The response never contains the database error text, address or credentials. The log says only that the database check failed.
- The database connection has a timeout of a few seconds, so the health check does not hang.
- Connections are checked before use, so the app recovers after a database outage without a restart.
- CORS allows only the addresses in `CORS_ORIGINS`.

### Database

- One normal login role, `dogovor`, owns two databases: `dogovor_dev` and `dogovor_test`.
- The app never uses the `postgres` admin account.
- The user runs the commands that create the role and databases, and types the passwords at a prompt.

### Tests

- Tests refuse to run if the test database name does not end in `_test`.
- During tests, the app receives only the test database URL, so it cannot reach the development database.

### Frontend

- React with Vite and Tailwind CSS.
- The page has four states:

| State | When |
|---|---|
| Loading | The health check has not answered yet |
| Working | The API returned 200 |
| Database unavailable | The API returned 503 |
| API unreachable | There was no usable answer from the API |

- Both error states have a "Try again" button.
- The API call is in `services/api.js`.

### Configuration

| File | Variables |
|---|---|
| `backend/.env` | `DATABASE_URL`, `TEST_DATABASE_URL`, `CORS_ORIGINS` (separated by commas), `API_HOST`, `API_PORT` |
| `frontend/.env` | `VITE_API_URL`, `FRONTEND_PORT` |

- Only the `.env.example` files are committed, with placeholder values.
- If a required backend variable is missing, the app stops at startup and names the variable.
- The frontend server uses exactly `FRONTEND_PORT` or fails, so its address always matches `CORS_ORIGINS`.

### Packages

- `backend/requirements.txt` lists the packages used directly, with exact versions, including the test packages.
- `frontend/package-lock.json` is committed.
- oxlint, which comes with the Vite React template, is removed because this part has no linting.

### GitHub Actions

- One workflow runs on every pull request, with two jobs: the backend tests on a temporary PostgreSQL 18 database, and the frontend build.
- The temporary database needs no password, so none is committed. It exists only while the job runs.

## Changes to `tech-stack.md`

These are agreed with the user. They are made in task group 1, before anything is installed.

- Add **uvicorn** (runs FastAPI) and **pydantic-settings** (reads `.env` files) to the backend.
- Add **httpx2** to the tests. FastAPI's test client needs it, and using plain httpx is deprecated.
- Add **503** to the status code table: the database is unavailable, health endpoint only.
- Add the rule that every API endpoint is under `/api`.
- Add the rule that tests refuse to run on a database whose name does not end in `_test`.
- Say that GitHub Actions also builds the frontend on every pull request.

## Context

- `CLAUDE.md` says that 1b adds a command to migrate, but the roadmap does not include Alembic in 1b. The user decided that Alembic is added in Phase 2, so `CLAUDE.md` is corrected in task group 6.
- Checked on the development PC on 23 December 2026: Python 3.14, Node 26 and PostgreSQL 18 are installed, the PostgreSQL service is running, and ports 8000 and 5173 are free.
- The API uses port 8000 and the frontend uses port 5173 in the example files.
- The deadline for the whole project is 10 January 2027, so this part stays as small as possible.

## Open questions

None. No decision in `tech-stack.md` is due in this phase.
