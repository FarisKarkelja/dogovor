# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Read first

Before any work, read specs/mission.md, specs/tech-stack.md and specs/roadmap.md. Do not add, swap or remove libraries or tools unless tech-stack.md is updated first with the user's agreement.

## Git rules

- You may create and switch branches.
- When you think something is finished, stop. Tell me what changed, ask if
  I want to commit, and suggest two or three short commit messages. I can
  pick one, change it or write my own.
- Commit only after I approve, with exactly the message I approved. One
  approval is for one commit. This applies in every mode.
- Never push, and never create or merge a pull request. I do that.
- Never commit on main and never merge branches locally.
- Approving a plan or spec is not approval to commit.
- Ask before any command that rewrites history or discards work, such as
  amend, reset, rebase, or deleting a branch.

## Project

Dogovor is a client log for freelance web developers, built as a university course project in 10 fixed phases. The specs are the source of truth:

- `specs/mission.md`: what the app does, its principles and what is out of scope
- `specs/tech-stack.md`: the technical decisions and rules for each area, and the open decisions
- `specs/roadmap.md`: the phases, their "done when" conditions and the status table

If a task conflicts with a spec, say so and ask. Do not quietly change either one.

## Working on a phase

1. Find the current phase in the status table in `specs/roadmap.md`. Do not start work that belongs to a later phase.
2. Work from that phase's folder, `specs/YYYY-MM-DD-feature-name/`. If it does not exist yet, ask the user about the feature spec before writing it, then write `requirements.md`, `plan.md` and `validation.md`. Do not write code until the user approves the spec.
3. Check "Open decisions" in `specs/tech-stack.md`. Ask the user about any that are due in this phase instead of choosing an answer.
4. Use one branch per phase, named like `feature/phase-3-authentication`, and one commit per task group in `plan.md`. Each phase has one pull request.
5. Go through `validation.md` before calling the phase done.
6. When the phase is done, stop, list the commits and tell the user how to test it.

## Commands

Run these in PowerShell, in the folder shown. The first-time setup, including the databases and `.env` files, is in `README.md`.

| Task | Folder | Command |
|---|---|---|
| Install the backend | `backend/` | `.\.venv\Scripts\python -m pip install -r requirements.txt` |
| Run the backend | `backend/` | `.\.venv\Scripts\python run.py` |
| Create or update the tables | `backend/` | `.\.venv\Scripts\python -m alembic upgrade head` |
| Go back one migration | `backend/` | `.\.venv\Scripts\python -m alembic downgrade -1` |
| Create a migration, with the next number | `backend/` | `.\.venv\Scripts\python -m alembic revision --autogenerate --rev-id 0004 -m "short description"` |
| Add or reset the demo data | `backend/` | `.\.venv\Scripts\python seed.py` |
| Run all tests | `backend/` | `.\.venv\Scripts\python -m pytest` |
| Run a single test | `backend/` | `.\.venv\Scripts\python -m pytest tests/test_health.py::test_health_when_database_answers` |
| Install the frontend | `frontend/` | `npm ci` |
| Run the frontend | `frontend/` | `npm run dev` |
| Build the frontend | `frontend/` | `npm run build` |

The migration and seed commands use the development database. A downgrade deletes tables with all their data, so ask the user first.

## Architecture

The code is a FastAPI backend (`backend/`) and a React frontend (`frontend/`) over one PostgreSQL database.

- **Data model:** a freelancer (`users`) has clients and tags, a client has projects, and a project has requests and notes. Requests and tags are many-to-many through `request_tags`. Each note or request can have one row in `embeddings`.
- **Three layers in `backend/app`:**
  - `routers/`: addresses and status codes, no rules or queries
  - `schemas/`: input and answer models, no database
  - `services/`: rules, queries and saving, nothing about HTTP
- **"Request" means a change request** from a client, not an HTTP request.
- **Several ways in, one ownership rule:** the web app, the weekly n8n email, the MCP server and the Ask page all use the same records. Each one must limit results to a single freelancer. Requests and notes sit two levels below the client, so check ownership through project and client.

### Folder `backend/app/mcp`

The MCP server. It is a part of the FastAPI app, at the address `/mcp`.

- `login.py`: checks the login token of every call, and gives a tool its user and database session
- `tools.py`: the server and its five tools

`/mcp` has its own login check instead of `CurrentUser`. It is not in the OpenAPI schema, so `test_login.py` and `test_ownership.py` do not cover it. Its tests are `test_mcp_login.py` and `test_mcp_tools.py`.

To add a tool:

1. The list of tools is a decision in `specs/tech-stack.md`. Ask the user and update that file first.
2. Write the tool in `tools.py` as a normal function, never `async`. An `async` tool would block the whole app during a query.
3. Keep it as thin as a router: no rules and no queries, only a call to `services/`, with the schemas of the API. A list returns at most `MAX_RECORDS` records and the total.
4. Take the user only from `user_session()`, never from an argument. Put `tool_errors()` around it if the service can raise `NotFound`.
5. Mark a tool that only reads with `READ_ONLY`, and one that only adds with `ONLY_ADDS`. Keep its docstring short and exact, because the agent chooses a tool by it.
6. Add its entries in `test_mcp_tools.py`: always in `TOOLS`, in `READ_ONLY` if it only reads, in `WITH_ID` if it takes the id of a record, and its wrong arguments in `BAD_VALUES`. These entries decide which ownership tests it gets.

### The Ask page

The page sends a question to `POST /api/ask`, and Google Gemini writes the answer. The design is in `specs/2027-01-01-ask-page/requirements.md`. Besides its router and schema, it has these files in `backend/app`:

- `gemini.py`: the two calls to Gemini, one for embeddings and one for the answer. Only this file calls Google.
- `question_limit.py`: counts the questions in memory, at most 50 per user in 24 hours
- `services/ask.py`: the steps of one question, and choosing the sources
- `services/search.py`: the search by words and by meaning, and merging both
- `services/embeddings.py`: finds the missing and outdated embeddings, and saves new ones

Its tests are `test_ask.py`, `test_gemini.py`, `test_search.py` and `test_embeddings.py`.

To change it:

1. Every problem with Gemini becomes `GeminiUnavailable`, and the page then shows matching records. Saving a note or request never uses Gemini.
2. Only a call that gets 503 is made once more, after 1 second. No other failed call is repeated, and there is never a third try.
3. A log line has only the name of the call and the status code, the type of the error or our own short text. Never log Google's text, the message of an error, a question, a record or an answer.
4. A change of `record_text()`, `VECTOR_SIZE` or the embedding model makes every embedding outdated. The next questions create them again, at most 50 records each time, and this uses the free quota.
5. Both searches use the same fields of a record. So change `record_text()` in `services/embeddings.py` and `record_columns()` in `services/search.py` together.
6. The model chooses sources only by number. `choose_sources()` ignores every number that was not sent.
7. Tests never call Gemini. The fixture `gemini` in `conftest.py` replaces the network, and a test puts the answers that it needs in `gemini.answers`, with the helpers in `fake_gemini.py`. A call without a prepared answer makes the test fail.

### Folder `automations/`

- `weekly-summary.json`: the n8n workflow of the weekly email, exported from n8n
- `n8n_reader.sql`: creates `n8n_reader`, the read-only database user of n8n, with the placeholder `replace-me` as its password

n8n runs in the Docker container `n8n`. The setup is step 10 in `README.md`.

To change the workflow:

1. The user changes it in n8n, tests it, publishes it and exports it over the same file. The steps are under "Change the workflow" in `README.md`. Never start a run yourself, because it sends real email.
2. Check the export for secrets with the two commands there. Also check that each credential has only an id and a name, and that `settings` still has `"timezone": "Europe/Sarajevo"`.
3. If the query needs a new column, add it to `n8n_reader.sql` too. The user then runs part 2 of that file again in DBeaver.

### Folders in `frontend/src`

- `pages/`: one file per address. The addresses are in `App.jsx`, and a page that needs a login goes inside `RequireLogin`.
- `components/`: the parts that pages share, the page frames, and one form per record type
- `hooks/`: loading and saving
- `services/api.js`: every API call
- `stores/auth.js`: the token and the logged-in user
- `utils/`: dates, and the words for status, priority and filters
- `fonts/`: the local font files

### Shared parts for a new page

Use these instead of writing new ones. `EditProjectPage.jsx` and `ProjectForm.jsx` show most of them together.

- **Loading:** the hook `useLoad`, with `LoadState` for loading, errors, "Try again" and a missing record. Define the load function outside the component, or it loads again and again.
- **Forms:** the hook `useSave`, with `RecordForm` around the fields. Each field is a `Field`, also a dropdown list or a text with several lines.
- **A record's page:** `RecordHeader` for the dark green card at the top, with `PathLine` for the way back.
- **Lists:** `RecordList` with a `RecordLink` for each record, or a `RequestLink` for a request.
- **Delete:** `DeleteDialog`, always outside the form.
- **Look:** `Card`, and `Button` or `ButtonLink`.

### Servers for development

`.mcp.json` has the server `dogovor` and two ready-made servers. These two are only tools for development, so nothing in `backend/` or `frontend/` uses them.

- **Context7:** the current documentation of a library. Its questions go to an outside service, so never put code, data or secrets of the project in them.
- **Playwright:** a browser to look at the running app, not for automated tests. If a page needs a login, the user logs in by hand in the window that it opens. It saves files in `.playwright-mcp/`, which Git ignores.

## Rules that are easy to break

- Another freelancer's record returns 404, never 403. Every endpoint that touches user data needs a test for this.
- Every new API route uses the shared login check: give it a parameter `user: CurrentUser`, from `backend/app/dependencies.py`. Only a route that must be public goes without it, and it must be added to `PUBLIC_ROUTES` in `backend/tests/test_login.py`.
- Every new protected route also needs an entry in `ROUTES` in `backend/tests/test_ownership.py`.
- Every query for a freelancer's records goes through `backend/app/services/ownership.py`. The only exception is the query of the weekly email in `automations/weekly-summary.json`, which reads the database directly and groups the requests by user.
- The shared field rules for text, email addresses and ids are in `backend/app/schemas/fields.py`.
- A request and its tags must belong to the same freelancer. The database does not check this, so the backend must.
- Overdue is calculated from the due date and status. Never store it or add it as a status. The rule exists twice, in `backend/app/services/requests.py` and in the query of the weekly email, so change both together.
- Change the schema only through Alembic migrations, each with a working downgrade.
- Tests use the separate PostgreSQL test database, never SQLite or the development database. Gemini is always mocked, so no test needs a key or internet.
- PostgreSQL 18 runs directly on Windows, not in Docker. `psql` is not on PATH: use `C:\Program Files\PostgreSQL\18\bin\psql.exe`.
- All frontend API calls go in `services/api.js`.
- Show a date, or get today's date, only with `utils/dates.js`. A `Date` object can move a date by a day.
- Use colours only by their names in `index.css`, such as `bg-main`. The colours of Tailwind are switched off.
- On the Ask page, the model only chooses sources by number. The backend builds the source list from the retrieved records, never from the model's text.
- Do not use pgvector, a separate vector database, or any feature that ties the app to one hosting provider.
- Never read, print or commit `.env` files.
- Never print `DOGOVOR_TOKEN` or a list of all environment variables. The token gives access like a password.
- Never log or print `GEMINI_API_KEY`. It is sent only in a header, never in an address.
- Never ask the user to paste a secret. Tell them which `.env` variable to set.
- Use invented demo data in seeds, tests and examples, never real client data.
