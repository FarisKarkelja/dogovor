# Phase 1 plan: Skeleton

Branch: `feature/phase-1b-skeleton`

There are six task groups, done in this order. Each group ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

## 1. Spec and decisions

1. Write this spec folder.
2. In `roadmap.md`, mark 1a as done and 1b as in progress.
3. After the user approves the spec, make the agreed changes to `tech-stack.md`. They are listed in `requirements.md`.

**Finished when:** the user has approved the spec, and `tech-stack.md` agrees with it.

## 2. Ignore rules

1. Add Python rules to `.gitignore`: virtual environment, `__pycache__` and the pytest cache.
2. Add Node rules: `node_modules` and the build output.

**Finished when:** `git check-ignore` confirms that these paths and `.env` files are ignored, and that `.env.example` files are not.

## 3. Backend

1. The user creates the role and databases in PowerShell. The first command asks for a new password for `dogovor`. Every command asks for the `postgres` password.

   ```powershell
   & "C:\Program Files\PostgreSQL\18\bin\createuser.exe" -U postgres --pwprompt dogovor
   & "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres -O dogovor dogovor_dev
   & "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres -O dogovor dogovor_test
   ```

2. Create the virtual environment and `requirements.txt`, then install the packages: FastAPI, uvicorn, SQLAlchemy, psycopg, pydantic-settings, pytest and httpx2.
3. Add `backend/.env.example`. The user copies it to `backend/.env` and fills in the password.
4. Add the settings, which read the environment variables.
5. Add the database connection, with the timeout and the check before use.
6. Add the FastAPI app with CORS and `GET /api/health`.
7. Add a start script that uses `API_HOST` and `API_PORT`.
8. Add the test setup, with the `_test` name check, and these tests:
   - the database answers: 200 and the exact body
   - the database is down: 503 and the exact body
   - the database is down: no error text, address or credentials in the response or the log
   - CORS allows an address in the list and does not allow another one
   - the name check accepts a name that ends in `_test` and refuses one that does not

The "database is down" tests use an address where no database is listening, so the PostgreSQL service keeps running.

**Finished when:** all tests pass, and `GET /api/health` returns 200 on the running app.

## 4. Frontend

1. Create the React app with Vite, in JavaScript. Remove the template's sample content and oxlint.
2. Add Tailwind CSS with its official Vite plugin.
3. Add `frontend/.env.example`. The user copies it to `frontend/.env`.
4. Make the Vite server use exactly `FRONTEND_PORT`.
5. Add `services/api.js` with the health call.
6. Add the page with its four states and the "Try again" button, for mobile first.

**Finished when:** the page shows the correct state with the backend running and with it stopped, and the build succeeds.

## 5. GitHub Actions

1. Add one workflow in `.github/workflows/` that runs on every pull request.
2. Backend job: Python 3.14, a temporary PostgreSQL 18 database named `dogovor_test`, then the tests.
3. Frontend job: Node 26, a clean install from `package-lock.json`, then the build.

**Finished when:** the workflow file is reviewed and committed. Its first real run is on the pull request, which the user creates, so it is checked in `validation.md`.

## 6. Run instructions

1. Write the README:
   - what the app is, in one or two sentences
   - what must be installed
   - how to create the role and databases
   - how to create the `.env` files, including how to write a password with special characters in a database URL
   - how to run the backend and frontend
   - how to run the tests
2. Update `CLAUDE.md`:
   - replace "There is no code yet" with the real commands to install, run and test, including a single test
   - say that the migrate command is added in Phase 2

**Finished when:** every command in the README and `CLAUDE.md` has been run and works.

## After the last group

Go through [validation.md](validation.md), then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
