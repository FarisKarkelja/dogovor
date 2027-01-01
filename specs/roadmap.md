# Roadmap

There are 10 phases, in a fixed order set by the course.

**Deadline:** working, tested and deployed by 10 January 2027.

## Status

| Phase | Name | Status |
|---|---|---|
| 1a | Constitution | ✅ Done |
| 1b | Skeleton | ✅ Done |
| 2 | Database schema | ✅ Done |
| 3 | Authentication | ✅ Done |
| 4 | Core backend | ✅ Done |
| 5 | Core frontend | ✅ Done |
| 6 | Automation (n8n) | ✅ Done |
| 7 | MCP server | ✅ Done |
| 8 | RAG | In progress |
| 9 | Deployment and CI/CD | Not started |
| 10 | Final polish | Not started |

## Rules for every phase

- Phase 1 was split into 1a and 1b. From Phase 2 on, each phase has one spec folder, one branch named `feature/phase-N-name`, and one pull request.
- Two phases are never combined and the order never changes.
- Each task group in `plan.md` gets one commit.
- A fix after the merge gets its own branch and pull request.
- The project needs at least 10 merged pull requests in total.
- A phase is done only when all tests pass, including those from earlier phases.
- After a phase's pull request is merged, mark the phase done with ✅ in the status table. This change is committed on the next branch, never directly on main. Phase 10 has no next branch, so it marks itself done in its own pull request.

### Phase specs

Each phase has one spec folder, `specs/YYYY-MM-DD-feature-name/`, dated the day the spec is started. It contains:

- **`requirements.md`**: scope, what is out of scope, decisions and context.
- **`plan.md`**: numbered task groups, each ending in one commit.
- **`validation.md`**: the merge checklist:
  - all tests pass, including those from earlier phases
  - API checks (curl or Postman) with expected status codes
  - manual UI checks, where the phase has a UI

## Phases

### 1. Constitution and skeleton

**Done when:** mission, tech stack, roadmap and CLAUDE.md are committed; FastAPI, React and PostgreSQL run locally; a health endpoint answers.

- **1a. Constitution:** write `mission.md`, `tech-stack.md` and `roadmap.md`, review and correct them, then create `CLAUDE.md` with `/init`. After that, and before the first commit of this branch, add a `.gitignore` that covers `.env` files.
- **1b. Skeleton:** before any code or install, add Python and Node rules to `.gitignore`. Then build a minimal FastAPI app, React app and database connection, the health endpoint with its first test, `.env.example` files, run instructions, and a GitHub Actions workflow that runs the tests on every pull request.

The Phase 1 spec folder is written at the start of 1b.

### 2. Database schema

**Done when:** users, clients, projects, requests, notes, tags and request_tags are created by Alembic migrations, with seed data and tests. Requests and tags are many-to-many.

Exact columns, types, keys and constraints are decided in this phase's spec.

### 3. Authentication

**Done when:** register, log in and log out work, API routes and pages are protected, and tests pass.

- **First the API:** register, log in and protected routes.
- **Then the pages:** register and login pages, logout and protected pages.

Decided in the Phase 2 spec:

- Registration also asks for a name.
- The seed creates a real Argon2 hash from a demo password in an environment variable. The password is never written in the code, the README or Git. If the variable is missing, the seed stops with a clear message.

### 4. Core backend

**Done when:** CRUD endpoints for clients, projects, requests, notes and tags are validated and tested, including tests that one user can never read or change another user's data.

Suggested order: clients and projects; then requests, tags and notes.

Decided in the Phase 2 spec: the backend checks that a request and its tags belong to the same freelancer, with a test.

Decided in the Phase 3 spec: every new route uses the shared login check, and CORS gets the methods for update and delete.

Decided in the Phase 4 spec: `GET /api/requests` lists all own requests, with filters for status and overdue.

### 5. Core frontend

**Done when:** React pages for all of these entities work through the API, with loading and error states, on mobile and desktop.

Suggested order: layout, clients and projects; then requests, tags and notes.

Decided in the Phase 2 spec: before deleting a client or project, the UI asks for confirmation and says that everything under it is deleted permanently.

Decided in the Phase 4 spec:

- A form sends `null` for an empty optional field, not an empty text.
- An answer to a delete has no body, but `services/api.js` now expects JSON in every answer.
- `GET /api/requests` shows what is open and what is late in all projects.

### 6. Automation (n8n)

**Done when:** the workflow emails the weekly summary of open and overdue requests, and its export is committed without secrets.

Decided in the Phase 4 spec: `GET /api/requests` has filters for status and overdue.

Decided in the Phase 6 spec: "open" includes requests in progress. The workflow reads the database directly, so it does not use these filters.

### 7. MCP server

**Done when:** an agent can list, create and update requests and search notes (at least 3 tools, at least 1 write).

Decided in the Phase 4 spec: the MCP tools use the functions in `services/`, with the same schemas and the same ownership query.

Decided in the Phase 7 spec:

- The server runs in the FastAPI app at `/mcp`, over Streamable HTTP. Every call needs the login token of the app.
- There are five tools: `list_projects`, `list_requests`, `search_notes`, `create_request` and `update_request`. No tool deletes something or changes tags.

### 8. RAG

**Done when:** the Ask page answers from the user's own notes and requests and shows its sources.

Suggested order: embeddings and search; then the Ask page.

Decided in the Phase 4 spec: the search uses the shared ownership query. A request description and a note each have at most 5,000 characters.

Decided in the Phase 5 spec: a note has no page of its own, so a source on the Ask page links to the note's project. The menu has space for a fifth link.

Decided in the Phase 8 spec:

- The search is by words and by meaning, and the answer uses the best 5 records. Without Gemini, the word search still shows matching records.
- Embeddings are created when the user asks, so saving a record never depends on Gemini.
- Only the records that the model names by number are shown as sources.
- Each user has 50 questions in 24 hours.
- There is no chat history and no new MCP tool.

### 9. Deployment and CI/CD

**Done when:** Terraform creates the hosting, GitHub Actions tests every pull request and deploys every merge to main, a health check passes, the live URL works, and n8n, MCP and Ask are checked against the live app.

The hosting provider must be chosen before this phase's spec is written.

Before any Terraform file is added, add Terraform rules to `.gitignore`, including state files and `.tfvars`.

Suggested order: hosting with Terraform; then automatic deployment with the health check; then checking n8n, MCP and Ask on the live app.

Decided in the Phase 3 spec:

- The live app has its own `JWT_SECRET`.
- The backend runs as one process, because the login attempt limit is in its memory.
- Each login uses about 64 MB of memory for a moment, which matters on a small server.
- The frontend hosting answers every page address with `index.html`, so a refresh on `/login` works.

Decided in the Phase 4 spec: the time zone of the live database decides when a new day starts, for overdue and the default `agreed_on`.

Recorded in the Phase 6 spec:

- The live database needs its own `n8n_reader`. The time zone of that database also decides what is overdue in the weekly email.
- A new address for n8n needs a new redirect address in Google Cloud.
- The app does not verify email addresses. On the public URL, someone could register with another person's address, and that person would get the weekly email. This must be decided before n8n reads the live database.

Recorded in the Phase 7 spec:

- The MCP server accepts only localhost as the host name. The live host name must be allowed, or every call gets 421.
- The address in `.mcp.json` and in the token commands changes.
- If the hosting has a proxy in front of the app, uvicorn must trust its headers.

Recorded in the Phase 8 spec:

- Google's terms allow only the paid tier for an app that is available to users in the EEA, Switzerland or the United Kingdom, and a public URL is available there. This decision is still open. The options are that only approved accounts can use the Ask page, or the paid tier. It must be decided before this phase's spec is written.
- The live app has its own `GEMINI_API_KEY`, as a secret of the hosting.
- An answer can take more than 30 seconds, so a proxy in front of the app must wait that long.
- A restart or a new deployment clears the counted questions.

### 10. Final polish

**Done when:** the README is complete, all checks are green and there are no known bugs.

The README must include:

- the live URL
- how to run the app locally
- the commands to run the whole project on macOS and Linux. The Linux commands are tested.
- how to run the tests
- how to connect the MCP server

Optional, if time allows: a few Vitest tests for the auth store and `services/api.js`.

Optional, if time allows: a small page in the app that helps a user connect an AI agent.
