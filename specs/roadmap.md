# Roadmap

There are 10 phases, in a fixed order set by the course.

**Deadline:** working, tested and deployed by 10 January 2027.

## Status

| Part | Name | Status |
|---|---|---|
| 1a | Constitution | ✅ Done |
| 1b | Skeleton | ✅ Done |
| 2 | Database schema | In progress |
| 3a | Authentication API | Not started |
| 3b | Authentication pages | Not started |
| 4 | Core backend | Not started |
| 5 | Core frontend | Not started |
| 6 | Automation (n8n) | Not started |
| 7 | MCP server | Not started |
| 8 | RAG | Not started |
| 9 | Deployment and CI/CD | Not started |
| 10 | Final polish | Not started |

## Rules for every phase

- A phase may be split into small parts, but two phases are never merged and the order never changes.
- The final split of a phase is decided in its own spec. The splits suggested below are only suggestions, except 1a/1b and 3a/3b, which are fixed.
- Each part has its own branch and at least one pull request. The project needs at least 10 merged pull requests in total.
- A phase is done only when all tests pass, including those from earlier phases.
- After a part's pull request is merged, mark the part done with ✅ in the status table. This change is committed on the next branch, never directly on main. Phase 10 has no next branch, so it marks itself done in its own pull request.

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

- **3a. API:** register, log in and protected routes.
- **3b. Pages:** register and login pages, logout and protected pages.

Decided in the Phase 2 spec:

- Registration also asks for a name.
- The seed creates a real Argon2 hash from a demo password in an environment variable. The password is never written in the code, the README or Git. If the variable is missing, the seed stops with a clear message.

### 4. Core backend

**Done when:** CRUD endpoints for clients, projects, requests, notes and tags are validated and tested, including tests that one user can never read or change another user's data.

Suggested split: clients and projects; then requests, tags and notes.

Decided in the Phase 2 spec: the backend checks that a request and its tags belong to the same freelancer, with a test.

### 5. Core frontend

**Done when:** React pages for all of these entities work through the API, with loading and error states, on mobile and desktop.

Suggested split: layout, clients and projects; then requests, tags and notes.

Decided in the Phase 2 spec: before deleting a client or project, the UI asks for confirmation and says that everything under it is deleted permanently.

### 6. Automation (n8n)

**Done when:** the workflow emails the weekly summary of open and overdue requests, and its export is committed without secrets.

### 7. MCP server

**Done when:** an agent can list, create and update requests and search notes (at least 3 tools, at least 1 write).

### 8. RAG

**Done when:** the Ask page answers from the user's own notes and requests and shows its sources.

Suggested split: embeddings and search; then the Ask page.

### 9. Deployment and CI/CD

**Done when:** Terraform creates the hosting, GitHub Actions tests every pull request and deploys every merge to main, a health check passes, the live URL works, and n8n, MCP and Ask are checked against the live app.

The hosting provider must be chosen before this phase's spec is written.

Before any Terraform file is added, add Terraform rules to `.gitignore`, including state files and `.tfvars`.

Suggested split: hosting with Terraform; then automatic deployment with the health check; then checking n8n, MCP and Ask on the live app.

### 10. Final polish

**Done when:** the README is complete, all checks are green and there are no known bugs.

The README must include:

- the live URL
- how to run the app locally
- how to run the tests
- how to connect the MCP server

Optional, if time allows: a few Vitest tests for the auth store and `services/api.js`.
