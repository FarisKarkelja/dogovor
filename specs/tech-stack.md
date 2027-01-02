# Tech stack

These decisions apply to every phase. Changing one means changing this file first.

## Overview

| Area | Decision |
|---|---|
| Backend | Python 3.14, FastAPI, uvicorn, SQLAlchemy 2 (synchronous), Pydantic 2, pydantic-settings, email-validator, psycopg 3, httpx2 |
| Migrations | Alembic |
| Frontend | React with Vite, JavaScript, React Router, Zustand, Tailwind CSS |
| Database | PostgreSQL 18 |
| Login | JWT access tokens (PyJWT), Argon2 password hashes (argon2-cffi) |
| Tests | pytest, and FastAPI's test client, which needs httpx2 |
| Automation | n8n |
| MCP server | Official MCP Python SDK |
| Ask page (RAG) | Google Gemini API for answers and embeddings |
| CI/CD | GitHub Actions |
| Infrastructure | Terraform; the hosting provider is an open decision |
| Development tools | Context7 and Playwright, ready-made MCP servers that are not part of the app |

Planned folders: `backend/`, `frontend/`, `automations/`, `infra/`, `specs/` and `.github/workflows/`.

## Backend

- Every API endpoint is under the `/api` prefix, for example `/api/clients`. The only exception is the MCP server, at `/mcp`.
- Responses are JSON with meaningful status codes:

| Code | Used for |
|---|---|
| 200 | Successful read or update |
| 201 | Record created |
| 204 | Record deleted, no body |
| 400 | Body that cannot be read, such as invalid UTF-8 |
| 401 | Missing, invalid or expired login |
| 404 | Record does not exist, or belongs to another freelancer |
| 409 | Conflict, such as an email that is already registered or a tag name that is already used |
| 422 | Validation error |
| 429 | Too many login attempts |
| 503 | Database unavailable, health endpoint only |

- Another freelancer's record returns 404 and not 403, so the API does not reveal that it exists.
- 422 answers never repeat the input, because it can contain a password.
- CORS allows only the frontend addresses listed in an environment variable, and only the methods and headers that the frontend uses.
- Python packages are listed in `requirements.txt`.
- The code in `backend/app` has three layers, with one file per record type in each:
  - `routers/`: addresses and status codes, without rules or queries
  - `schemas/`: input and answer models, with the shared field rules
  - `services/`: the rules and the database work, without anything about HTTP
- `dependencies.py` has the login check that the routers share.
- Updates use `PATCH`: a missing field stays as it is.
- Unknown fields give 422, and the answer does not repeat their names. Only register and login ignore them.
- Long texts have at most 5,000 characters, and lists have no paging.
- Overdue uses the date of the database.
- The full design is in the [Phase 4 spec](2026-12-24-core-backend/requirements.md).

## Frontend

- All API calls are in one file, `services/api.js`.
- Every screen that loads or saves data has loading and error states.
- Layouts are built for mobile first, then widened for desktop.
- Text entered by users is never rendered as raw HTML.
- There is one menu, at the bottom on a phone and at the top on a desktop. Its icons are our own SVG drawings, without a package.
- Forms have their own page, except for tags, which are edited in their list. Filters are in the address.
- Every delete is confirmed in one shared dialog, the browser's own `<dialog>` element.
- Each colour has one name in `index.css`, and components use only these names. The font is Outfit, from local files. There is no dark version.
- The full design is in the [Phase 5 spec](2026-12-26-core-frontend/requirements.md).

## Database

- Local development uses PostgreSQL 18 installed on Windows, without Docker.
- There are two databases: one for development and a separate one for tests.
- All schema changes are made only through Alembic migrations, never by hand.
- Every migration has a working downgrade, checked by upgrading, downgrading and upgrading again on the test database.
- Primary keys are integers created by PostgreSQL.
- Deleting a record deletes everything under it, with `ON DELETE CASCADE`.
- CHECK constraints refuse blank text, uppercase emails and unknown status or priority values. PostgreSQL enum types are not used.
- The full design is in the [Phase 2 spec](2026-12-23-database-schema/requirements.md).
- DBeaver is used only to view and check the database.
- `psql` is not on PATH, so run instructions use its full path: `C:\Program Files\PostgreSQL\18\bin\psql.exe`.

## Login and passwords

- The API returns a JWT access token, and the frontend sends it in the `Authorization` header.
- The token expires after 8 hours. There are no refresh tokens.
- The token contains only the user id, when it was created and when it expires. It is signed with HS256.
- Every protected route loads the user from the database, so a deleted user is refused immediately.
- The frontend keeps the token in `localStorage`.
- Logging out deletes the token in the frontend.
- The JWT secret comes from an environment variable, `JWT_SECRET`. The app does not start if it is missing or has fewer than 32 characters.
- Passwords are hashed with Argon2 and are never stored or logged in plain text.
- A password has 15 to 128 characters, with no rules about symbols or capital letters.
- After 5 failed attempts for one email in 15 minutes, login answers 429. The counts are in the backend's memory, so it must run as one process.
- The full design is in the [Phase 3 spec](2026-12-24-authentication/requirements.md).

## Tests

- Every phase that adds backend logic adds pytest tests for:
  - success cases
  - validation errors
  - missing or invalid login
  - another freelancer cannot see or change this data
- Tests run on the PostgreSQL test database, never on SQLite or the development database.
- Tests refuse to run if the test database name does not end in `_test`.
- Gemini is mocked, so tests need no API key or internet.
- MCP tools and the RAG search logic are tested too.
- The UI is checked by hand on desktop and mobile, using the phase's `validation.md`.
- There are no end-to-end tests. A few Vitest tests for the auth store and `services/api.js` are optional in Phase 10.

## Automation (n8n)

- The workflow emails a weekly summary of open and overdue requests: one email per freelancer, with only their own requests. "Open" means every request that is not done.
- n8n runs locally in Docker, without npx and n8n Cloud. It reaches PostgreSQL on Windows through `host.docker.internal`.
- It reads the database directly, as the read-only user `n8n_reader`, which can read only the columns that the email needs and never a password hash.
- It runs every Monday at 8:00 (`Europe/Sarajevo`), and a missed run is sent late. It can also be started by hand.
- It sends with the Gmail node and Google OAuth. The Google app is Internal and may only send email.
- A freelancer without unfinished requests gets no email. Addresses that end in `@example.com` are skipped.
- Reading is tried 3 times, but sending only once, so no email is sent twice.
- There is no AI in this workflow.
- Its export is committed to `automations/` without secrets.
- The full design is in the [Phase 6 spec](2026-12-28-n8n-automation/requirements.md).

## MCP server

- It uses the package `mcp`, version 2, without extras.
- It runs in the FastAPI app, as one route `/mcp`, over Streamable HTTP and without sessions. It does not use stdio, because the same server must work on the live URL.
- Every call needs the app's JWT in the `Authorization` header. The user comes only from the token, never from an argument of a tool. There is no OAuth.
- It has five tools. `list_projects`, `list_requests` and `search_notes` read, `create_request` and `update_request` write. No tool deletes something or changes tags.
- The tools are a thin layer over `services/`, with the same schemas and ownership rules as the API. They do not depend on the transport.
- A tool that lists or searches returns at most 50 records and the total number.
- `search_notes` finds the notes that contain every word, in any order.
- `update_request` changes only the fields that are sent, and `due_date: null` removes the date.
- A failed call gives a short tool error without internal details.
- `.mcp.json` has the servers for Claude Code: `dogovor`, Context7 and Playwright. It has the name of the token variable, never a token.
- The n8n workflow is not a tool, because one run emails every freelancer.
- The full design is in the [Phase 7 spec](2026-12-30-mcp-server/requirements.md).

## Ask page (RAG)

- The Gemini API free tier provides both answers and embeddings, with one API key in a backend environment variable, `GEMINI_API_KEY`. The app starts without it.
- The models are `gemini-embedding-2`, with 768 numbers in each vector, and `gemini-3.5-flash-lite`. Their names are configurable through environment variables.
- The backend calls Gemini over plain HTTP with `httpx2`, without the official SDK, and only in `gemini.py`. Answers use the Interactions API with `store: false`. If Google answers 503, the same call is made once more after 1 second. No other failed call is repeated.
- Search covers only the logged-in user's notes and requests. One record is one chunk.
- The search is hybrid: by words with PostgreSQL full-text search and its `english` setting, and by meaning with embeddings. Reciprocal Rank Fusion merges both, and the best 5 records are used.
- Embeddings are stored in our own PostgreSQL, in the table `embeddings` with a plain array column. Similarity is computed in Python.
- There is no pgvector and no separate vector database, because the data is small.
- Missing and outdated embeddings are created when the user asks. Saving a note or request never depends on Gemini.
- The model answers only from the found records. Their text is data, never instructions, and the model has no tools.
- The model returns only the numbers of the records that it used. The backend builds the source list from its own records, never from text the model writes.
- If the records do not have the answer, the page says so and shows the closest records.
- If Gemini is unavailable, the page still shows matching records, with a clear message. If the question has no embedding, they come from the word search.
- Each user has 50 questions in 24 hours, because the whole app shares one free quota. After that, only the word search works. The counts are in the backend's memory, like the login attempts.
- The API key and the texts of questions, records and answers are never logged.
- Only demo data is used, never real client data, because Google may use free tier content to improve its products.
- The full design is in the [Phase 8 spec](2027-01-01-ask-page/requirements.md).

## CI/CD and hosting

- From Phase 1b, GitHub Actions runs the tests on every pull request, using a temporary PostgreSQL 18 database on GitHub's machines. It also builds the frontend.
- From Phase 9, every merge to main is deployed, but only if the tests pass. A health endpoint is checked after each deployment.
- The app is live on a public URL, with its infrastructure in Terraform.
- Nothing may depend on a feature that works with only one hosting provider.

## Configuration and secrets

- All URLs, ports and secrets are read from environment variables, from Phase 1b on.
- Local secrets are in `.env` files, which are in `.gitignore`.
- Only `.env.example` files with placeholder values are committed.
- Once the app is deployed, secrets are in the hosting and GitHub Actions secret settings.
- Never commit an API key, password or connection string, and never ask anyone to paste one.
- Frontend variables that start with `VITE_` are visible in the browser, so they never hold secrets.

## Run instructions

The README has clear steps to run everything locally. It starts in Phase 1b, is updated whenever a phase changes how the app runs, and is completed in Phase 10. By then it must include:

- the live URL
- how to run the app locally
- how to run the tests
- how to connect the MCP server

## Open decisions

| Decision | Decide in |
|---|---|
| Hosting provider, which must support PostgreSQL 18 and Terraform | Before the Phase 9 spec |
| Where n8n runs once the app is live | Before the Phase 9 spec |
| How the live Ask page meets Google's terms, which allow only the paid tier for users in the EEA, Switzerland and the United Kingdom: only approved accounts can use the Ask page, or the paid tier | Before the Phase 9 spec |
