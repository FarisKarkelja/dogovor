# Dogovor

Dogovor (Bosnian for "agreement") will be a client log for freelance web developers. It is a university course project.

**What works now:** a FastAPI backend, a PostgreSQL database with all its tables and demo data, and a React page that shows whether the API and database are running.

**What is planned:** login, pages for clients, projects, change requests and notes, and more. None of it exists yet. See [specs/roadmap.md](specs/roadmap.md) for the plan and the current status.

> **Demo data only.** Use only invented names, emails and notes. Never enter real client data.

These steps are for Windows and PowerShell.

## 1. Check what is installed

You need Git, Python 3.14, Node.js 26 and PostgreSQL 18.

```powershell
git --version
python --version
node --version
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" --version
```

You should see a version from each command: Python `3.14`, Node `v26` and PostgreSQL `18`.

## 2. Get the code

```powershell
git clone https://github.com/FarisKarkelja/dogovor.git
cd dogovor
```

This is the project folder. To return to it from `backend` or `frontend`, run `cd ..`.

## 3. Create the databases

Do this once. The first command asks you to choose a password for the new `dogovor` account and to type it twice. Every command then asks for the password of `postgres`, the admin account from the PostgreSQL installation. Nothing appears while you type a password.

```powershell
& "C:\Program Files\PostgreSQL\18\bin\createuser.exe" -U postgres --pwprompt dogovor
& "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres -O dogovor dogovor_dev
& "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -U postgres -O dogovor dogovor_test
```

No message means that it worked. "Already exists" means that you did this step before.

Check it by logging in with the `dogovor` password:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U dogovor -d dogovor_dev -c "SELECT datname FROM pg_database WHERE datname LIKE 'dogovor%' ORDER BY datname"
```

You should see `dogovor_dev`, `dogovor_test` and `(2 rows)`.

## 4. Set up the backend

From the project folder:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

You should see a line that starts with `Successfully installed`. You can ignore a notice about a new version of pip.

Create your settings file and open it:

```powershell
Copy-Item .env.example .env
notepad .env
```

Replace `your-password` in **both** database lines with the `dogovor` password, then save. If the password has one of these characters, write its code instead:

| Character | `@` | `:` | `/` | `#` | `?` | `%` | `$` | space |
|---|---|---|---|---|---|---|---|---|
| Code | `%40` | `%3A` | `%2F` | `%23` | `%3F` | `%25` | `%24` | `%20` |

The `.env` file holds your password. Git ignores it, so never commit it or share it.

## 5. Create the tables and demo data

You are still in the `backend` folder. Create the tables first:

```powershell
.\.venv\Scripts\python -m alembic upgrade head
```

You should see `Running upgrade` twice. If you do not see it, the tables were already there.

Then add the demo data:

```powershell
.\.venv\Scripts\python seed.py
```

You should see `Demo data created:` and the number of records in each table.

- The data is invented: two demo users with clients, projects, change requests, notes and tags. Use this database only for demo data.
- Running the second command again replaces the two demo users and everything under them, including your changes. Other users are not touched.
- Nobody can log in as a demo user yet.

## 6. Set up the frontend

You are still in the `backend` folder, so move to `frontend`:

```powershell
cd ..\frontend
npm ci
Copy-Item .env.example .env
```

You should see a line that starts with `added`. This `.env` file needs no changes.

If PowerShell says that running scripts is disabled, write `npm.cmd` instead of `npm` in every command, for example `npm.cmd ci`.

## 7. Run the app

Use two PowerShell windows, both starting in the project folder.

**Window 1, the backend:**

```powershell
cd backend
.\.venv\Scripts\python run.py
```

You should see `Uvicorn running on http://127.0.0.1:8000`.

**Window 2, the frontend:**

```powershell
cd frontend
npm run dev
```

You should see `Local: http://localhost:5173/`.

Open http://localhost:5173 in your browser. You should see **Everything is working**.

To check only the API, open a third window:

```powershell
curl.exe -i http://localhost:8000/api/health
```

You should see `200 OK` and `{"status":"ok","database":"ok"}`.

**To stop the app,** press Ctrl+C in each window. If you see `Terminate batch job (Y/N)?`, type `Y` and press Enter.

## 8. Run the tests

The app does not have to be running. From the project folder:

```powershell
cd backend
.\.venv\Scripts\python -m pytest
```

The last line should say that every test passed, for example `149 passed`. The tests use only `dogovor_test`, never your development database.

To run a single test:

```powershell
.\.venv\Scripts\python -m pytest tests/test_health.py::test_health_when_database_answers
```

You should see `1 passed`.

To check that the frontend builds, move from `backend` to `frontend`:

```powershell
cd ..\frontend
npm run build
```

You should see `built in` and a time.

## If something goes wrong

| What you see | What to do |
|---|---|
| The page says **API unreachable** | Start the backend (step 7, window 1), then click "Try again". |
| The page says **Database unavailable** | Check the password in `backend/.env`, then restart the backend. Also check that the `postgresql-x64-18` service is running: `Get-Service postgresql-x64-18`. |
| `Field required` when the backend starts | The variable named above that message is missing from `backend/.env`. Compare the file with `backend/.env.example`. |
| `relation "users" does not exist`, or the same with another table | The tables are missing. Run the first command in step 5. |
| `Port 5173 is already in use` | The frontend is already running in another window. Stop it there. |
| `Tests refuse to run` | `TEST_DATABASE_URL` in `backend/.env` must end in `dogovor_test`. |
