# Phase 1 validation: Skeleton

Part 1b can be merged when every box is checked. The commands assume the ports in the example files: 8000 for the API and 5173 for the frontend.

## Automated checks

- [x] All backend tests pass locally on `dogovor_test`.
- [x] The tests refuse to run when `TEST_DATABASE_URL` points to a name that does not end in `_test`.
- [x] The frontend build succeeds locally.

## API checks

Use `curl.exe` in PowerShell, because plain `curl` is a different command there.

- [x] With everything running, `curl.exe -i http://localhost:8000/api/health` returns 200 and `{"status": "ok", "database": "ok"}`. Spaces in the JSON do not matter.
- [x] With `-H "Origin: http://localhost:5173"` added, the response has an `access-control-allow-origin` header with that address.
- [x] With `-H "Origin: http://example.com"` instead, the response has no `access-control-allow-origin` header.

## UI checks

Check each state at a mobile width (375 px) and at a desktop width. Nothing is cut off, and the page does not scroll sideways.

- [x] **Loading** shows while the check is running. Slow the network down in the browser tools to see it.
- [x] **Working** shows when the API and database are running.
- [x] **Database unavailable** shows during the outage check below.
- [x] **API unreachable** shows when the backend is stopped.
- [x] "Try again" shows the working state once the problem is fixed, without reloading the page.

## Real database outage

This stops every database on the PC. Use a PowerShell window opened as administrator, and leave the backend and frontend running.

1. Run `Stop-Service postgresql-x64-18`.
   - [x] `/api/health` returns 503 and `{"status": "error", "database": "unavailable"}` within 10 seconds.
   - [x] The page shows the database unavailable state.
   - [x] The response and the backend log contain no database error text, address or credentials.
2. Run `Start-Service postgresql-x64-18`.
   - [x] `/api/health` returns 200 again, without restarting the backend.
   - [x] The page recovers with "Try again".

## README from a fresh clone

Stop the running app first, so the ports are free. Clone the branch from the local project folder into a new folder outside the project. No push is needed.

- [x] Following only the README, the app runs and the tests pass. The role and databases already exist, so those steps are only read and compared with what was done.
- [x] The clone is deleted afterwards, because it contains `.env` files.

## No secrets committed

- [x] `git ls-files` shows no `.env` file, only `.env.example` files.
- [x] The `.env.example` files contain only placeholder values.
- [x] The workflow file contains no password or key.

## Scope and documents

- [x] Nothing from Phase 2 or later is included: no tables, Alembic, login, React Router or Zustand.
- [x] Every installed library is allowed by `tech-stack.md`.
- [x] The commands in `CLAUDE.md` work, including the one for a single test.
- [x] There is one approved commit for each task group in `plan.md`.

## On the pull request

The user pushes the branch and creates the pull request.

- [x] The backend test job is green.
- [x] The frontend build job is green.

## Phase 1 is done when

- [x] Mission, tech stack, roadmap and `CLAUDE.md` are committed (part 1a).
- [x] FastAPI, React and PostgreSQL run locally.
- [x] The health endpoint answers.
- [x] The pull request for 1b is merged.

After the merge, 1b is marked ✅ in `roadmap.md` on the next branch, never directly on main.
