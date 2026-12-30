# Phase 7 requirements: MCP server

## Goal

An AI agent such as Claude Code works with one freelancer's own requests and notes. It lists projects and requests, searches notes, and creates and updates requests, through an MCP server that follows the same rules as the app.

## In scope

- An MCP server at `/mcp` in the FastAPI app, with five tools
- The check of the app's login token on every call
- One new package, `mcp==2.4.1`
- Tests of the tools, the login and the ownership rules
- `.mcp.json` with the server `dogovor` and two ready-made servers for development, Context7 and Playwright
- `README.md`, `CLAUDE.md`, `tech-stack.md` and `roadmap.md`

## Out of scope

- A tool that deletes something
- Tools for clients and tags, and tools that write notes
- A list of notes without a search word
- OAuth and a sign-in page for agents
- A stdio server
- The n8n workflow as a tool, because one run emails every freelancer
- Automated end-to-end tests. Playwright is only a tool for development.
- The live URL (Phase 9) and search by meaning (Phase 8)
- Changes in `frontend/`, migrations and the CI workflow

## Decisions

| Topic | Decision | Reason |
|---|---|---|
| Place | In the FastAPI app, as one route `/mcp` | one process, one address and one deployment in Phase 9 |
| Transport | Streamable HTTP, without sessions and with JSON answers | it works on the live URL too, and nothing stays in memory between calls |
| Login | The app's JWT in the `Authorization` header of every call | the same login as in the app |
| User | Only from the token, never from an argument of a tool | the agent cannot choose another freelancer |
| Limit | At most 50 records in one answer, with the total number | the agent sees that something is missing and can use a filter |
| Note search | Every word must appear, in any order | simple, and it works for Bosnian and English |
| `update_request` | Title, description, status, priority and due date | these are the fields that the agent can fill in without guessing |
| Remove a due date | `due_date: null`. A missing field stays as it is. | the same rule as `PATCH` in the API |
| Tags | Visible in the answers, but no tool changes them | tags are saved as a complete list of ids and no tool lists tags, so a wrong list would remove some |
| Context7 and Playwright | Shared in `.mcp.json` | the setup is visible for the course, and it needs no key |

### Why not stdio

The course lab uses stdio. There, Claude Code starts the server as a program on the same computer and talks to it directly.

- The same server must work on the live URL in Phase 9. Claude Code cannot start a program on the hosting, but it can call an address.
- A stdio server has no `Authorization` header, so it would need a second way to log in.

The tools know nothing about the transport. Only `login.py` reads the token of the HTTP call. So stdio stays possible as a fallback, with another way to pass the token. It is not built in this phase.

## Package

`mcp==2.4.1`, the [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk), without extras.

| Needs | Our version |
|---|---|
| Python 3.11 or newer, and it lists 3.14 | 3.14.11 |
| Pydantic 2.12 or newer | 2.14.4 |
| Starlette 0.48 or newer on Python 3.14 | 1.11.2, with FastAPI 0.168.4 |

- A dry run of the install changes none of our versions. It adds 11 packages, `mcp` included.
- In version 2 the class is `MCPServer`. Older tutorials use `FastMCP`, which no longer exists.

## The tools

| Tool | Arguments | Answer |
|---|---|---|
| `list_projects` | none | `total` and `projects` |
| `list_requests` | `status`, `overdue`, `project_id`, all optional | `total` and `requests` |
| `search_notes` | `words`, and an optional `project_id` | `total` and `notes` |
| `create_request` | `project_id` and `request` | the saved request |
| `update_request` | `request_id` and `changes` | the saved request |

- **`list_projects`:** all own projects with every field from the API and the client's id and name. The order is by client name, then by project name.
- **`list_requests`:** the same records and order as `GET /api/requests`, so what is not done comes first. `status` can have several values. The filters work together.
- **`search_notes`:** `words` has 1 to 200 characters. A note matches when its text contains every word. Capital and small letters are the same, and `%` and `_` are normal characters. Each note has its project and client. The newest agreement comes first.
- **`create_request`:** `request` has a title and a description, and optionally a status, a priority and a due date. The defaults are the same as in the API.
- **`update_request`:** `changes` has only the fields that change.

Rules for all tools:

- Field rules, ids and answers use the schemas of the API. An unknown field inside `request` or `changes` is refused, also `tag_ids`.
- The SDK ignores an unknown argument next to them, such as `user_id`. It has no effect.
- `total` counts all matching records, also those after the first 50. Texts are never shortened.
- Descriptions are short and exact, because the model chooses a tool by them. They say what the tool returns, when a filter helps, and how a due date is removed.
- `list_projects`, `list_requests` and `search_notes` are marked as read-only for the agent.

### Errors

A failed call gives a tool error that the agent can read.

| Case | What the agent sees |
|---|---|
| The record is missing, or belongs to another freelancer | "Project not found." or "Request not found.", the same in both cases |
| A wrong argument | the name of the field and the rule, without the value |
| Anything unexpected | only "Error executing tool" and the name of the tool |

- The SDK writes "Error executing tool" and the name before every message.
- The tools raise `ToolError` for the errors from `services/errors.py`. The SDK does the other two cases itself.
- The details of an unexpected error are only in the backend window.

## Login

1. The SDK reads the `Authorization` header and gives the token to our check, a `TokenVerifier`.
2. The check uses `find_user_by_token` from `services/auth.py`, so an expired token and a deleted user are refused as in the API.
3. A call without a valid token gets 401 before any tool runs.
4. The tool loads the user by the id from the checked token.

The server publishes no OAuth address, because a client would look for a sign-in page that does not exist.

### The token for Claude Code

The user runs these commands in PowerShell, not in Claude Code. A window asks for the email and password, and nothing secret is shown.

```powershell
$login = Get-Credential -Message "Dogovor email and password"
$body = @{ email = $login.UserName; password = $login.GetNetworkCredential().Password } | ConvertTo-Json
$env:DOGOVOR_TOKEN = (Invoke-RestMethod http://127.0.0.1:8000/api/auth/login -Method Post -ContentType "application/json; charset=utf-8" -Body $body).access_token
Remove-Variable login, body
claude
```

- These commands are for Windows. The commands for macOS/Linux are in `README.md`, step 11. They use only Python, which the app needs anyway. They are written in this phase, but not tested yet. The Linux commands are tested in Phase 10. The macOS commands should work the same way, but they are not tested.
- The token exists only in this window and in the programs started from it. It is not saved on disk.
- `.mcp.json` has only the name of the variable, `${DOGOVOR_TOKEN}`.
- **After 8 hours** every call gets 401. The user closes Claude Code, runs the commands again and continues with `claude --continue`. A restart is needed because Claude Code gets the variable only when it starts.
- **Fallback:** if Claude Code does not send the header, the work stops and the user decides about a token file with a helper script (`headersHelper`).

## Parts of the code

| File | What it does |
|---|---|
| `backend/app/mcp/login.py` (new) | checks the token, finds the user of a call and opens the database session |
| `backend/app/mcp/tools.py` (new) | the server, the five tools, the limit and the tool errors |
| `backend/app/main.py` | the route `/mcp`, and starting the MCP server together with the app |
| `backend/app/schemas/` | the request fields without tags, and answers with project and client |
| `backend/app/services/` | the three additions below |

- The tools are a thin layer, like the routers: no rules and no queries.
- The SDK documentation mounts the server at `/`. We add one route for `/mcp` instead. With a mount at `/`, the API answers 404 instead of 405 for a wrong method, and `/api/clients/` no longer leads to `/api/clients`. This was tested with our version of FastAPI.
- The fields without tags become the base of `NewRequest` and `RequestChanges`, so every field rule still exists once.

### A slow query does not block the app

Checked in the code of `mcp` 2.4.1 and with a test, in task group 2:

- **Tools:** the SDK runs a normal function in a worker thread, so other calls continue. An `async` function would run on the event loop and block them. So every tool is a normal function, and it reads all its data before it returns.
- **Token check:** the SDK awaits it on the event loop. `login.py` moves its query to a worker thread with `to_thread.run_sync` from `anyio`.
- **Test:** it locks the table `users` and then `projects`, so that the token check and then the tool has to wait. `/api/health` still answers in that time.

### New in the services

The search in notes was planned. Two small additions are needed too:

- **All own projects:** the current service lists the projects of one client, but no tool lists clients. Without this list, an agent cannot find the id of a project.
- **A project filter for the list of all requests:** with it, the agent also reaches the requests of one project when there are more than 50 in total.

All three start from the queries in `services/ownership.py`. A project filter first checks that the project belongs to the user.

## `.mcp.json`

```json
{
  "mcpServers": {
    "dogovor": {
      "type": "http",
      "url": "http://127.0.0.1:8000/mcp",
      "headers": { "Authorization": "Bearer ${DOGOVOR_TOKEN}" }
    },
    "context7": {
      "type": "http",
      "url": "https://mcp.context7.com/mcp"
    },
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@0.0.88", "--isolated"]
    }
  }
}
```

- Claude Code asks once before it uses the servers from this file.
- **Context7** gives current library documentation. Its questions go to an outside service, so they never contain code, data or secrets of the project.
- **Playwright** controls a browser. With `--isolated`, it does not save the browser profile, so no login stays on disk. It saves pages and screenshots in `.playwright-mcp/`, so this folder is in `.gitignore`.
- Both start on Windows as written here. `npx` does not need `cmd /c`.
- Neither is part of the app.

## Tests

- **In memory:** the client of the SDK talks to the server directly. This covers what the tools do. It skips the HTTP login, so the test sets the user.
- **Over HTTP:** the login, and two freelancers with real tokens on the same running app.
- The SDK starts a server only once per process, so all HTTP tests share one running app.
- No new test package is needed. `anyio`, which is already installed, runs the asynchronous tests.

## Accepted limits

- The search finds parts of words, but no other forms: "menu" finds "menus", but "menus" does not find "menu", and "racun" does not find "račun".
- Claude Code and the commands that it runs can read `DOGOVOR_TOKEN`. `CLAUDE.md` gets the rule never to print it.
- A note or a request can contain text that looks like an instruction to the agent. In its default mode, Claude Code asks before it uses a tool, and there is no delete tool.
- Without a token or a running backend, Claude Code shows `dogovor` as failed. This does not affect other work.

## Changes to other documents

The status in `roadmap.md` and the boxes of the Phase 6 `validation.md` change together with this spec. The other changes are made in task group 1, after the user approves this spec.

- **`roadmap.md`:** Phase 6 is done and Phase 7 is in progress. Phase 7 gets its decisions, and Phase 9 gets the notes from "Recorded for later phases" below.
- **Phase 6 `validation.md`:** tick the last three boxes. Pull request #8 is merged and both jobs were green.
- **`tech-stack.md`:**
  - "MCP server" gets the decisions above and a link to this spec
  - `/mcp` is the one address of the backend outside `/api`
  - Context7 and Playwright are listed as development tools, not as parts of the app
  - the open decision for Phase 7 is removed

`README.md` and `CLAUDE.md` change in the last task group. Phase 10 in `roadmap.md` then also gets an optional page that helps a user connect an AI agent. `mission.md` does not change.

## Recorded for later phases

**Phase 9:**

- The SDK accepts only localhost as the host name. The live host name must be allowed, or every call gets 421.
- The address in `.mcp.json` and in the token commands changes.
- If the hosting has a proxy in front of the app, uvicorn must trust its headers.

## Context

- One open decision in `tech-stack.md` is due in this phase: how the MCP server runs, and how it proves which freelancer it acts for. Both are answered above.
- The user made these decisions on 30 December 2026.
- The Phase 4 spec decided that the tools use the functions in `services/`, with the same schemas and the same ownership query.
- Sources: the SDK pages on [adding a server to an app](https://py.sdk.modelcontextprotocol.io/run/asgi/), [authorization](https://py.sdk.modelcontextprotocol.io/run/authorization/), [errors](https://py.sdk.modelcontextprotocol.io/servers/handling-errors/) and [testing](https://py.sdk.modelcontextprotocol.io/get-started/testing/), and [MCP in Claude Code](https://code.claude.com/docs/en/mcp).
- "Request" means a change request from a client, not an HTTP request.

## Open questions

None.
