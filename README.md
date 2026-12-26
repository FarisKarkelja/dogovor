# Dogovor

Dogovor (Bosnian for "agreement") is a client log for freelance web developers. It is a university course project.

**What works now:** you can register, log in and log out, and add, read, change and delete your own clients, projects, change requests, notes and tags. Home shows what is overdue and what is due next, and the Requests page has filters. The pages fit a phone and a desktop screen. A status page shows whether the API and database are running. The app is a React frontend, a FastAPI backend and a PostgreSQL database, with demo data.

**What is planned:** a weekly email with open and overdue requests, an MCP server for AI agents, an Ask page that answers from your own notes and requests, and a live version on a public URL. None of them exists yet. See [specs/roadmap.md](specs/roadmap.md) for the plan and the current status.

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

Create your settings file, and a random value for `JWT_SECRET`:

```powershell
Copy-Item .env.example .env
.\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
```

You should see 64 random letters and numbers. Copy them, then open the settings file:

```powershell
notepad .env
```

Change these values, then save:

- **`JWT_SECRET`:** replace `replace-me` with the random value. The backend signs every login with it.
- **`DEMO_PASSWORD`:** replace `replace-me` with a password that you choose for the two demo users. Use 15 to 128 letters, numbers and hyphens.
- **Both database lines:** replace `your-password` with the `dogovor` password. If it has one of these characters, write its code instead:

| Character | `@` | `:` | `/` | `#` | `?` | `%` | `$` | space |
|---|---|---|---|---|---|---|---|---|
| Code | `%40` | `%3A` | `%2F` | `%23` | `%3F` | `%25` | `%24` | `%20` |

`JWT_SECRET`, `DEMO_PASSWORD` and the database password are secret. Git ignores the `.env` file, so never commit it or share it.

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
- The demo users are `lejla.demo@example.com` and `marko.demo@example.com`. The password of both is your own `DEMO_PASSWORD`.
- After you run it again, anyone who was logged in as a demo user must log in again.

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

Open http://localhost:5173 in your browser. You should see the **Log in** page. Log in as `lejla.demo@example.com` with your `DEMO_PASSWORD`. You should then see Home, with **Welcome, Lejla Demo** and:

- **3 requests are overdue**, with a list of these requests
- the numbers 5 for **Open** and 2 for **In progress**
- 3 requests under **Due next**

The due dates count from the day of the seed. If your numbers are different, open a third window in the `backend` folder, run the seed again (step 5, second command) and log in again.

If you click **Create an account** instead, Home shows **Your first steps**, because a new account has no requests.

Look around as Lejla. The menu is at the top, or at the bottom of a narrow window or a phone screen.

1. Click **Clients** in the menu. You should see 3 clients.
2. Click **Nina Novak**. You should see her company, email and phone, and 2 projects.
3. Click **Restaurant website**. You should see its description, 3 requests and 2 notes.
4. Click **Navigation does not open on phones**. You should see the request with the label **Overdue**. The buttons under **Status** save a change at once, so do not click them yet.
5. Click **Requests** in the menu, then **Overdue**. You should see 3 requests. Choose **Bug** under **Tag**, and 2 of them stay.

Open http://localhost:5173/status. You should see **Everything is working**. This page needs no login.

To check only the API, open a third window:

```powershell
curl.exe -i http://localhost:8000/api/health
```

You should see `200 OK` and `{"status":"ok","database":"ok"}`.

**To stop the app,** press Ctrl+C in each window. If you see `Terminate batch job (Y/N)?`, type `Y` and press Enter.

## 8. Try the API

The backend from step 7 must be running. Open http://localhost:8000/docs in your browser. You should see **Dogovor API** and a list of all endpoints. This page needs internet.

1. Click `POST /api/auth/login`, then **Try it out**. Replace the two example values with `lejla.demo@example.com` and your `DEMO_PASSWORD`, then click **Execute**. Under **Server response** you should see `200` and an `access_token`. The **Curl** box now shows your password in plain text, so leave it out of screenshots.
2. Copy only the token, which is the long text after `"access_token":`, without the quotation marks.
3. Click **Authorize** at the top of the page. Paste the token under **Value**, click **Authorize**, then **Close**.
4. Click `GET /api/requests`, then **Try it out** and **Execute**. You should see `200` and a list of 8 change requests. The first one has `"overdue": true`, and the last one has `"status": "done"`.

The token works for 8 hours. Do not share it, because it gives access like a password.

## 9. Run the tests

The app does not have to be running. From the project folder:

```powershell
cd backend
.\.venv\Scripts\python -m pytest
```

The last line should say that every test passed, for example `861 passed`. The tests use only `dogovor_test`, never your development database.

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

## Update an older copy

Stop the app first. From the project folder, get the new code:

```powershell
git pull
```

**If your copy already has the Log in page,** start the backend and the frontend again as in step 7. That is all, because there is no new package, variable or migration.

**If your copy is from before login was added,** do the rest of this section. Install the new backend packages:

```powershell
cd backend
.\.venv\Scripts\python -m pip install -r requirements.txt
```

You should see a line that starts with `Successfully installed`.

Create a random value for `JWT_SECRET` and open your settings file:

```powershell
.\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
notepad .env
```

You should see 64 random letters and numbers. Copy them. Add these two lines at the end of `.env`, replace both values as in step 4, then save:

```
JWT_SECRET=replace-me
DEMO_PASSWORD=replace-me
```

Run the seed again, so that the demo users get your `DEMO_PASSWORD`. This replaces their records, as step 5 explains.

```powershell
.\.venv\Scripts\python seed.py
```

You should see `Demo data created:`. Then install the new frontend packages:

```powershell
cd ..\frontend
npm ci
```

You should see a line that starts with `added`. Now run the app as in step 7.

## If something goes wrong

| What you see | What to do |
|---|---|
| The page says **The API is not available** | Open http://localhost:5173/status. It shows whether the API or the database is the problem. If everything works there, look at the error in the backend window. |
| The page says **API unreachable** | Start the backend (step 7, window 1), then click "Try again". |
| The page says **Database unavailable** | Check the password in `backend/.env`, then restart the backend. Also check that the `postgresql-x64-18` service is running: `Get-Service postgresql-x64-18`. |
| `jwt_secret`, with `Field required` or `String should have at least 32 characters` | `JWT_SECRET` in `backend/.env` is missing or too short. Create a random value as in step 4. |
| `Field required` under any other name | The variable named above that message is missing from `backend/.env`. Compare the file with `backend/.env.example`. |
| `DEMO_PASSWORD is missing or has the wrong length` | Set it in `backend/.env` as in step 4, then run the seed again (step 5, second command). |
| **Wrong email or password** for a demo user | Use your own `DEMO_PASSWORD`. If you changed it in `backend/.env`, run the seed again (step 5, second command). |
| **Too many attempts** | Wait 15 minutes, or restart the backend. This happens after 5 wrong logins with one email. |
| `Not authenticated` on http://localhost:8000/docs | The token is missing, wrong or older than 8 hours. Reloading the page also removes it. Log in again as in step 8. If you see **Logout** after you click **Authorize**, click it first, then paste the new token. |
| `relation "users" does not exist`, or the same with another table | The tables are missing. Run the first command in step 5. |
| `Found another Vite dev process for this project` | The frontend is already running in another window. Stop it there. |
| `Port 5173 is already in use` | Another program uses this port, for example another copy of this project. Stop it there. |
| `Tests refuse to run` | `TEST_DATABASE_URL` in `backend/.env` must end in `dogovor_test`. |
