# Dogovor

Dogovor (Bosnian for "agreement") is a client log for freelance web developers. It is a university course project.

**What works now:** you can register, log in and log out, and add, read, change and delete your own clients, projects, change requests, notes and tags. Home shows what is overdue and what is due next, and the Requests page has filters. The pages fit a phone and a desktop screen. A status page shows whether the API and database are running. Every Monday, a weekly email lists your unfinished requests, if you set it up in step 10. An AI agent such as Claude Code can list, add and change your requests and search your notes, if you connect it in step 11. The Ask page answers a question from your own notes and requests and shows its sources, if you turn it on in step 12. The app is a React frontend, a FastAPI backend and a PostgreSQL database, with demo data. The email is sent by a workflow in n8n, an automation tool. The agent uses an MCP server, which is a part of the backend. MCP is a standard way for AI agents to use other programs. The answers on the Ask page come from Google Gemini, an AI model.

**What is planned:** a live version on a public URL. It does not exist yet. See [specs/roadmap.md](specs/roadmap.md) for the plan and the current status.

> **Demo data only.** Use only invented names, emails and notes. Never enter real client data.

These steps are for Windows and PowerShell. Only step 11 also has commands for macOS and Linux.

## 1. Check what is installed

You need Git, Python 3.14, Node.js 26 and PostgreSQL 18.

```powershell
git --version
python --version
node --version
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" --version
```

You should see a version from each command: Python `3.14`, Node `v26` and PostgreSQL `18`.

The weekly email in step 10 is optional. Only that step needs Docker Desktop and DBeaver. It also needs a Google account. The AI agent in step 11 is optional too, and only that step needs Claude Code. The answers on the Ask page in step 12 are also optional, and need only a Google account.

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

You should see `Running upgrade` three times. If you do not see it, the tables were already there.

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

The last line should say that every test passed, for example `1396 passed`. The tests use only `dogovor_test`, never your development database. They never call Google Gemini, so they need no key.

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

## 10. Set up the weekly email

This step is optional. Every Monday at 8:00, n8n sends each freelancer one email with their own unfinished requests: what is overdue, what is due in the next 7 days, and what comes later. n8n runs on your computer, in Docker.

You need:

- the tables from step 5
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [DBeaver](https://dbeaver.io/)
- a Google account from a school or company, which sends the emails

Without a school or company account, you cannot choose **Internal** in Google Cloud. You then need a personal Gmail account with 2-Step Verification and an app password, and an SMTP step in n8n instead of the Gmail step, which these instructions do not cover.

These steps were done with n8n 3.7.6. In another version, a button can have a different name.

### Start n8n

1. Start Docker Desktop and wait until it is running. Then run these commands in PowerShell:

   ```powershell
   docker volume create n8n_data
   docker run -d --name n8n --restart unless-stopped -p 127.0.0.1:5678:5678 -e GENERIC_TIMEZONE="Europe/Sarajevo" -e TZ="Europe/Sarajevo" -v n8n_data:/home/node/.n8n n8nio/n8n
   ```

   You should see `n8n_data`, and at the end a long line of letters and numbers. The first time, Docker also downloads n8n.

2. Open http://localhost:5678. You should see a form for an owner account. Fill it in with a new password. This account is only on your computer.
3. Skip the license key and the n8n Assistant if n8n offers them. You do not need them.

Your workflow and passwords for n8n are kept in `n8n_data`, so do not delete this volume.

### Create the database user

n8n gets its own database user, `n8n_reader`. It can read only what the email needs, and it cannot change anything.

1. In DBeaver, connect as `postgres`, with the host `localhost`, the port `5432` and the database `dogovor_dev`. The user `dogovor` is not allowed to create another user.
2. Open a new SQL script on this connection, and copy the text of `automations/n8n_reader.sql` into it.
3. In DBeaver, find the line that starts with `CREATE USER` and replace `replace-me` with a new password of letters and numbers. Do not change the file in the project, because Git would save your password.
4. Press Alt+X to run the whole script. You should see no error.
5. Save the password in a password manager, because n8n needs it later. Then delete the script in DBeaver, because DBeaver keeps scripts on the disk. You should no longer see it in the list of scripts.

### Set up Google Cloud

1. Open https://console.cloud.google.com and log in with your school or company account. Create a new project and select it. You should see its name at the top of the page.
2. Open **APIs & Services**, then **Library**. Find **Gmail API** and enable it. You should see that it is enabled.
3. Open **Google Auth Platform** and click **Get started**. Enter a name for the app and your email address, and choose **Internal** as the audience. Click **Create** at the end.
4. Open **Clients** and create a client of the type **Web application**. Add this address under **Authorized redirect URIs**:

   ```
   http://localhost:5678/rest/oauth2-credential/callback
   ```

5. Click **Create**. You should see a client ID and a client secret. Keep this page open until n8n is connected to Gmail, because Google shows the whole secret only once. Do not share it or save it in the project.

### Import the workflow

1. In n8n, create a new empty workflow. Click **…**, then **Import JSON**, and import `automations/weekly-summary.json`. You should see six steps, from **Every Monday at 8:00** to **Mark run as failed**.
2. The import does not keep the time zone. Click **…**, then **Settings**. Choose `Europe/Sarajevo` under **Timezone** and save. When you open the settings again, you should see `Europe/Sarajevo`.

### Connect n8n to the database

1. Open the step **Read unfinished requests** and create a new credential in it. Name it `Dogovor database`.
2. Fill in these fields:

   | Field | Value |
   |---|---|
   | Host | `host.docker.internal` |
   | Database | `dogovor_dev` |
   | User | `n8n_reader` |
   | Password | the password that you chose in DBeaver |
   | Port | `5432` |
   | SSL | Disable |

   Do not write `localhost` as the host. Inside Docker, it means the container and not your computer.

3. Save it. You should see **Connection tested successfully**.

### Connect n8n to Gmail

1. Open the step **Send email** and create a new credential in it. Name it `Gmail Dogovor`. Do not use your email address in the name, because the name is saved in the project when you export the workflow.
2. Copy the client ID and the client secret from Google Cloud into it.
3. Turn on **Custom Scopes**. Under **Enabled Scopes**, delete everything and write only this:

   ```
   https://www.googleapis.com/auth/gmail.send
   ```

4. Click **Sign in with Google** and choose your school or company account. Google should ask only for permission to send email. If it asks to read or delete email, cancel and check the scopes.
5. You should see **Account connected**.

### Test it and turn it on

> **Every run sends real email.** It goes to every account in the app that has unfinished requests, except addresses that end in `@example.com`. The demo users get nothing. To see all accounts first, run `SELECT name, email FROM users;` in DBeaver.

1. In the app, create an account with your own email address. This is the only real address you need. Add an invented client, a project, and one request with yesterday as the due date.
2. In n8n, start the workflow from **Run by hand**. You should get an email with the subject `Your week in Dogovor: 1 overdue, 1 unfinished`.
3. Click **Publish**. You should see **Published**. The email now comes every Monday at 8:00.

Docker Desktop and PostgreSQL must be running at that time, but the app does not have to be. If n8n was off, it sends the missed email when it starts again.

To stop the emails, run `docker stop n8n`. To start them again, run `docker start n8n`.

### Change the workflow

1. Change it in n8n and test it with **Run by hand**. This sends real email again.
2. Click **Publish** again. Until you do, the Monday email still uses the old version.
3. Click **…**, then **Export JSON**. Save the file over `automations/weekly-summary.json`.
4. Check the file for secrets and email addresses. From the project folder:

   ```powershell
   Select-String -Path automations\* -Pattern "[\w.+-]+@[\w-]+\.\w+" -AllMatches
   Select-String -Path automations\* -Pattern "password", "secret", "token", "pinData"
   ```

   You should see only four lines from `n8n_reader.sql`, where the password is still `replace-me`, and `"pinData": {}` from `weekly-summary.json`. If you see anything else, do not commit the file.

## 11. Connect an AI agent

This step is optional. An AI agent can work with your requests and notes, with the same rules as the app. It sees only the records of the user who logs in here.

These steps use Claude Code. [Install it](https://code.claude.com/docs/en/setup) and log in to it first. It sends what it reads to Anthropic, so use only demo data.

### Connect Claude Code

1. Start the backend as in step 7, window 1. You should see `Uvicorn running on http://127.0.0.1:8000`.
2. Open a new PowerShell window in the project folder. Run these commands there, not in Claude Code:

   ```powershell
   $login = Get-Credential -Message "Dogovor email and password"
   $body = @{ email = $login.UserName; password = $login.GetNetworkCredential().Password } | ConvertTo-Json
   $env:DOGOVOR_TOKEN = (Invoke-RestMethod http://127.0.0.1:8000/api/auth/login -Method Post -ContentType "application/json; charset=utf-8" -Body $body).access_token
   Remove-Variable login, body
   ```

   A window asks for your email and password. Use `lejla.demo@example.com` and your `DEMO_PASSWORD`. After that, you should see no message. The login token is now in the variable `DOGOVOR_TOKEN`, only in this PowerShell window. It is not saved on the disk.

3. Start Claude Code from the same window, because no other window has the token:

   ```powershell
   claude
   ```

   The first time, Claude Code asks if you trust this folder. Then it shows a list of the new servers in the file `.mcp.json`, all already ticked. Keep `dogovor` ticked and choose **Enable selected**. The other two are only for development, and you can untick them with the space key. If `dogovor` is not in the list, you approved it before. If Claude Code asks only about `dogovor`, approve it.

4. Type `/mcp` and press Enter. You should see `dogovor` as connected, with 5 tools.
5. Go back with Esc and ask `List my projects in Dogovor`. Claude Code asks you before it uses a tool. Choose the normal **Yes**, not the answer that stops asking. This way you see every call before it runs. You should see Lejla's 4 projects with their clients.

### What you can ask

| Tool | What it does | Example |
|---|---|---|
| `list_projects` | Lists your projects with their clients | "List my projects in Dogovor" |
| `list_requests` | Lists your requests: all of them, or by status, by project or only the overdue ones | "Which of my requests are overdue?" |
| `search_notes` | Finds the notes that contain all your words | "Search my notes for menu price" |
| `create_request` | Adds a request to a project | "Add a request to Table booking: show the opening hours, due next Friday" |
| `update_request` | Changes the title, description, status, priority or due date of a request | "Set the request about the opening hours to in progress" |

The agent cannot delete anything or change tags. After it adds or changes a request, reload the page in the app. You should see the change there.

### When the agent must log in again

The token stops working in two cases:

- **After 8 hours.** Then it expires.
- **After you run the seed again** (step 5, second command). The seed creates the demo users again, so an old token for them stops working.

Close Claude Code and run the commands from point 2 again. Then continue your last conversation:

```powershell
claude --continue
```

`/mcp` should show `dogovor` as connected again. To connect as another user, do the same with their email and password.

### The same on macOS and Linux

> **These commands are not tested yet.** The Linux commands are tested in Phase 10. The macOS commands should work the same way, but they are not tested. For now, the other steps are only for Windows.

Start the backend from the `backend` folder:

```bash
.venv/bin/python run.py
```

You should see `Uvicorn running on http://127.0.0.1:8000`. Open a new terminal in the project folder, and copy all of this as one command:

```bash
export DOGOVOR_TOKEN=$(python3 -c '
import getpass, json, sys, urllib.request
print("Dogovor email: ", end="", file=sys.stderr, flush=True)
login = {"email": input(), "password": getpass.getpass()}
request = urllib.request.Request(
    "http://127.0.0.1:8000/api/auth/login",
    json.dumps(login).encode(),
    {"Content-Type": "application/json"},
)
print(json.load(urllib.request.urlopen(request))["access_token"])
')
```

It asks for your email and password. Nothing appears while you type the password, and it is not saved in the history of the terminal. After that, you should see no message. `HTTP Error 401` means a wrong email or password.

Start Claude Code from the same terminal:

```bash
claude
```

Everything after that is the same as on Windows, from point 3 on.

### Context7 and Playwright

`.mcp.json` also has two ready-made servers. They only help to develop Dogovor. The app does not use them, and the agent works without them.

- **Context7** gives Claude Code the current documentation of a library. Your question goes to an outside service, so never put code, data or secrets of the project in it.
- **Playwright** lets Claude Code open the app in a browser and click through it. It needs Google Chrome. It saves pages and screenshots in the folder `.playwright-mcp`, which Git ignores.

To use them, keep them ticked too in the list of new servers, and choose **Enable selected**. `/mcp` should then show `context7` and `playwright` as connected.

## 12. Turn on the Ask page

This step is optional. On the Ask page, you ask a question in normal words, and Google Gemini answers it from your own notes and requests. For this, the backend needs a key for Gemini.

- **The app also works without a key.** Then the Ask page gives no answer. It shows only the records that have words from your question.
- **It is free.** The free tier of Gemini is enough. Billing stays off.
- **Use only demo data.** The app sends your questions, notes and requests to Google. On the free tier, Google may use them to improve its products, and people may read them.

### How the answer is made

The app searches your notes and requests by words and by meaning, so it also finds a record that says the same thing in other words. It merges both results and takes the best 5 records. A Gemini model then writes the answer only from these records, and the page shows the ones that it used. If they do not have the answer, the page says so.

### Create a key

Google can change these pages, so a button can have a different name.

1. Open https://aistudio.google.com/projects and log in with a Google account. The first time, accept the terms. You should see a project, because Google creates the first one for you. If the list is empty, create a new project there.
2. Look at **Billing Tier** next to the project. It must be a project without billing. **Set up billing** means that billing is off, so do not click it.
3. Open https://aistudio.google.com/apikey and click **Create API key**. In the small window, enter a name, choose the project from point 2 and click **Create key**. You should see the new key in the list.
4. Copy the key. It is secret, so never share it, save it in the project or paste it into a chat.

### Add the key to the backend

1. Open your settings file. From the project folder:

   ```powershell
   cd backend
   notepad .env
   ```

2. Find the line `GEMINI_API_KEY=` and paste the key right after `=`, without spaces or quotation marks. If the line is missing, add it on a new line at the end of the file. Then save. The names of the two models need no changes.
3. If the backend is running, stop it with Ctrl+C, because it reads this file only when it starts. Return to the project folder with `cd ..`, and start the app as in step 7. You should see `Uvicorn running on http://127.0.0.1:8000`.

Git ignores the `.env` file, so the key is not saved in Git.

### Ask a question

Open http://localhost:5173, log in as `lejla.demo@example.com` and click **Ask** in the menu. Try these questions:

| Question | What you should see |
|---|---|
| What did we agree with Nina about the menu? | **Answer**: lunch and dinner are two separate lists, with prices in euros. The note about the menu is under **Sources**. |
| Koliko košta dostava? | **Answer**: 5 euros, in Bosnian, because the answer is in the language of the question. The note about delivery is under **Sources**. |
| What did we agree about parking? | **Not found**, because no record says anything about it. Under **Closest records**, you see what the search found. |

Gemini writes each answer again, so the words can be different. Always compare the answer with its sources. Click a request to open it, or a note to open its project.

- **No history:** each question stands alone, and the app does not save questions or answers.
- **At most 50 questions in 24 hours** for each user, because all users share one free quota. After that, the page shows only matching records.

To turn Gemini off again, delete the key after `GEMINI_API_KEY=` and restart the backend.

## Update an older copy

Stop the app first. From the project folder, get the new code:

```powershell
git pull
```

**If your copy already has the Log in page,** install the backend packages and update the tables:

```powershell
cd backend
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m alembic upgrade head
cd ..
```

The first command shows `Successfully installed`, or only `Requirement already satisfied` if no package is new. After the second, you should see `Running upgrade` once. It adds a table for the Ask page, and your records stay as they are. Then start the backend and the frontend again as in step 7. You do not have to add a new variable. Only answers on the Ask page need one, and step 12 explains it.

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

Update the tables. Then run the seed again, so that the demo users get your `DEMO_PASSWORD`. This replaces their records, as step 5 explains.

```powershell
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python seed.py
```

You should see `Running upgrade` at least once, and then `Demo data created:`. Then install the new frontend packages:

```powershell
cd ..\frontend
npm ci
```

You should see a line that starts with `added`. Now run the app as in step 7.

**If you also want the weekly email, an AI agent or answers on the Ask page,** do step 10, 11 or 12 after that. All three are optional.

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
| `No module named 'mcp'` | A new backend package is missing. Install it as in "Update an older copy", then start the backend again. |
| `relation "users" does not exist`, or the same with another table, such as `embeddings` | The tables are missing or too old. Run the first command in step 5. |
| `Found another Vite dev process for this project` | The frontend is already running in another window. Stop it there. |
| `Port 5173 is already in use` | Another program uses this port, for example another copy of this project. Stop it there. |
| `Tests refuse to run` | `TEST_DATABASE_URL` in `backend/.env` must end in `dogovor_test`. |
| `permission denied to create role` in DBeaver | You are connected as `dogovor`. Connect as `postgres`, then run the script again (step 10). |
| http://localhost:5678 does not open | Start Docker Desktop, then run `docker start n8n`. |
| `The container name "/n8n" is already in use` | n8n was already set up on this computer. Run `docker start n8n`. |
| n8n cannot connect to the database | In the credential, the host must be `host.docker.internal` and SSL must be Disable. Check the password of `n8n_reader`, and that PostgreSQL is running: `Get-Service postgresql-x64-18`. |
| `permission denied for table` in n8n | The tables were created again, so `n8n_reader` lost its rights. In DBeaver, as `postgres`, run part 2 of `automations/n8n_reader.sql` again. |
| `redirect_uri_mismatch` from Google | The redirect address in Google Cloud must be exactly the one in step 10. |
| The weekly email does not arrive | Open **Executions** in n8n. If the run is red, open it to see which step failed. If it is green, the account has no unfinished requests or its address ends in `@example.com`. Look in the spam folder too. |
| The weekly email comes at the wrong time, or without your last change | Check the time zone in the settings of the workflow (step 10), then click **Publish** again. |
| `Unable to connect to the remote server` after the token commands | The backend is not running. Start it (step 7, window 1), then run the commands again (step 11). |
| `/mcp` shows `dogovor` as failed, or you see `Missing environment variables: DOGOVOR_TOKEN` | Check that the backend is running (step 7, window 1). If it is, the token is missing, wrong or too old. Close Claude Code, run the token commands again (step 11), and start Claude Code from the same window. |
| `/mcp` does not show `dogovor` | Start Claude Code in the project folder. If you refused the server before, run `claude mcp reset-project-choices` in PowerShell, then start Claude Code again. |
| The Ask page says **No answer right now** | The backend window has a line that starts with `Gemini`. Find it in the rows below. |
| `call not made: no usable key` | `GEMINI_API_KEY` in `backend/.env` is empty, or it has a space or another wrong character. Add the key as in step 12, then restart the backend. |
| `call failed: 400`, `401` or `403` | Google does not accept the key. A new key can need a minute before it works. Then check that you copied the whole key. If it still fails, create a new one (step 12). Restart the backend after each change. |
| `call failed: 404` | The name of a model is wrong. Compare the two names in `backend/.env` with `backend/.env.example`, then restart the backend. |
| `call failed: 429` | The free quota is used up. Wait a minute and ask again. If it still fails, the quota for the day is used up. It starts again at midnight Pacific time, which is usually 9:00 in Sarajevo. Do not turn on billing. |
| `call failed: 500` or `503` | Gemini has a problem or too much work right now. Ask again in a few minutes. |
| `call failed:` with a word such as `ConnectError` or `ReadTimeout` | Gemini did not answer, or its answer was wrong. Check your internet connection, then ask again. |
| **You asked 50 questions today** | Wait, at most 24 hours, or restart the backend. Until then, the page shows only matching records. |
