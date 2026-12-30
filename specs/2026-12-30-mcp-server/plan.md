# Phase 7 plan: MCP server

Branch: `feature/phase-7-mcp-server`

There are five task groups, done in this order, in one pull request. Each group ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

The database schema and the frontend do not change. If a tool needs something that is not in the spec, the work stops and the user decides.

## Who does what

| Claude | The user |
|---|---|
| writes the code, the tests and `.mcp.json` | logs in with the PowerShell commands and starts Claude Code from that window |
| runs all tests on `dogovor_test` | tests the tools in that separate window and compares with the app |
| checks the files for secrets | approves the servers from `.mcp.json` |

The user tests the tools in a separate Claude Code window, started with the token. The window that writes the code is started without the token, so it never has it.

Claude never asks for a token or a password, and never prints one. The user only says whether a step worked.

## 1. Spec and decisions

1. Write this spec folder.
2. In `roadmap.md`, mark Phase 6 as done and Phase 7 as in progress. In the Phase 6 `validation.md`, tick the last three boxes.
3. After the user approves the spec, make the changes to `tech-stack.md` and `roadmap.md` that are listed in `requirements.md`.

**Finished when:** the user has approved the spec, and the other documents agree with it.

## 2. Server, login and the first tool

The connection from Claude Code comes early, so that we know soon if the login works.

1. Add `mcp==2.4.1` to `requirements.txt` and install it. All earlier tests must still pass, with the same number.
2. Add `app/mcp/login.py`: the token check, the user of a call and the database session.
3. Add the list of all own projects to `services/projects.py`, with its answer schema.
4. Add `app/mcp/tools.py` with the server and `list_projects`.
5. In `main.py`, add the route `/mcp` and start the MCP server together with the app.
6. Check in the installed SDK how it runs a normal (not async) tool function. A slow database query in a tool must not block other requests of the app. The SDK calls the token check as an async function, and it also reads the database, so the same rule applies there. Record the result in `requirements.md`, and add a test if it can be tested simply.
7. Add tests over HTTP:
   - every case from `BAD_LOGINS` in `test_login.py` and a deleted user give 401, and no tool runs
   - two freelancers with real tokens each get only their own projects, with the current and with an older protocol version
   - a call for another host name and a call from a page of another address are refused
   - there is no OAuth address
   - an unknown address of the API still gives 404 and a wrong method still gives 405, both as JSON
8. Add tests in memory for `list_projects`: all fields, the order, 51 projects give 50 and the total 51, and an empty list.
9. Add a test that every tool refuses a call without a user.
10. Add `.mcp.json` with `dogovor`.
11. In a separate window, the user runs the token commands from `requirements.md`, starts Claude Code and asks for the list of projects.

If step 11 does not work, the work stops and Claude asks the user about the fallback in `requirements.md`.

**Finished when:** all tests pass, and the user has seen their own projects in Claude Code.

## 3. Tools that read

1. Add the optional project filter to `list_all_requests` in `services/requests.py`, then the tool `list_requests`.
2. Add the search to `services/notes.py`, with its answer schema, then the tool `search_notes`.
3. Add tests in memory:
   - each filter alone and all together, and the order
   - 51 records give 50 and the total 51
   - words in any order, capital and small letters, also `č` and `Č`
   - `%` and `_` are normal characters
   - the newest agreement comes first, also with two notes on the same day
   - no match gives an empty list and the total 0
   - blank words, too many characters, a wrong status and a wrong id are refused

**Finished when:** all tests pass.

## 4. Tools that write

1. In `schemas/requests.py`, make the fields without tags the base of `NewRequest` and `RequestChanges`. The API does not change.
2. Add the tools `create_request` and `update_request`.
3. Add tests in memory:
   - the defaults, and exactly the fields of the answer
   - every value that the API refuses is refused here too, and nothing is saved
   - an unknown field and `tag_ids` are refused
   - a missing field stays, `null` removes the due date and is refused for every other field, and `{}` changes nothing
   - the tags of a request stay after an update
   - an unexpected error shows no details to the agent
4. Add an ownership test for all five tools, like the one in `test_ownership.py`:
   - another freelancer's record gives the same answer as a missing one, and no row in the database changes
   - every list shows only own records, and a new request is in the user's own project
   - a `user_id` as an extra argument changes nothing
   - a tool without an entry in this test makes it fail

**Finished when:** all tests pass, including those from Phases 1 to 6.

## 5. Development servers and run instructions

1. Add Context7 and Playwright to `.mcp.json`. Check on Windows that both start. If Playwright writes files in the project, add their folder to `.gitignore`.
2. Update `README.md`:
   - what works now and what is still planned
   - a new step 11, "Connect an AI agent": the token commands, the first start, what to ask, and what to do after 8 hours. The steps for the token and the MCP connection are written for Windows PowerShell and for macOS/Linux. The README says that the macOS/Linux commands are not tested yet. The Linux commands are tested in Phase 10. The macOS commands should work the same way, but they are not tested.
   - "Update an older copy", because there is a new package
   - the number of tests, and new rows under "If something goes wrong"
3. Update `CLAUDE.md`:
   - the folder `app/mcp/` and how to add a tool, with its entry in the ownership test
   - `/mcp` uses its own login check and is not in the OpenAPI schema, so it has its own tests
   - never print `DOGOVOR_TOKEN`
   - what Context7 and Playwright are for
4. In `roadmap.md`, add the optional page that helps a user connect an AI agent to Phase 10.

`.github/workflows/tests.yml` needs no change.

**Finished when:** every new or changed step in `README.md` has been done and works, except the macOS/Linux commands.

## After the last group

Go through [validation.md](validation.md). Its results get their own approved commit, as in Phase 6. Then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
