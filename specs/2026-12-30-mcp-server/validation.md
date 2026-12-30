# Phase 7 validation: MCP server

Phase 7 can be merged when every box is checked. The decisions to compare with are in [requirements.md](requirements.md).

Claude does the automated checks and checks the files. The user does the checks in Claude Code, because only the user knows `DEMO_PASSWORD`. Nobody pastes a token into a chat.

## Automated checks

- [ ] All tests pass locally on `dogovor_test`, including those from Phases 1 to 6.
- [ ] Every test listed in [plan.md](plan.md) exists.
- [ ] With one tool removed from the ownership test, that test fails. Put it back afterwards.
- [ ] The frontend build succeeds.

## All five tools work from Claude Code

Run the seed again and start the backend and the frontend. Then log in as Lejla with the commands from `README.md`, step 11, and start Claude Code from the same window.

- [ ] `/mcp` shows `dogovor` as connected, with exactly five tools.
- [ ] "List my projects in Dogovor" uses `list_projects` and gives 4 projects with their clients.
- [ ] "Which of my requests are overdue?" uses `list_requests` and gives 3, the same as on Home.
- [ ] "Search my notes for menu price" uses `search_notes` and gives the one note about the menu.
- [ ] "Add a request to Table booking: show the opening hours, due next Friday" uses `create_request`. The new request is in the app.
- [ ] "Set it to in progress and give it high priority" uses `update_request`. The change is in the app after a reload, and nothing else changed.
- [ ] "Remove its due date" removes only the date in the app.
- [ ] A change of a request that has tags keeps its tags.
- [ ] "Set request 2147483647 to done" gives "Request not found."

## Two freelancers

Before you change the user, note the id of one project and one request of Lejla from the address in the browser. Then close Claude Code, log in as Marko with the same commands and start it again.

- [ ] The lists and the search show only records of Marko.
- [ ] Marko asks for the requests of Lejla's project by its id, and to add a request to it. Both give "Project not found."
- [ ] Marko asks to change Lejla's request by its id. This gives "Request not found."
- [ ] In the app, the project and the request of Lejla are unchanged.

## A call without a valid token is refused

```powershell
curl.exe -i -X POST http://127.0.0.1:8000/mcp
curl.exe -i -X POST -H "Authorization: Bearer wrong" http://127.0.0.1:8000/mcp
```

- [ ] Both answer 401 with a `www-authenticate` header, and without any data.
- [ ] After `$env:DOGOVOR_TOKEN = "wrong"`, a new Claude Code session shows `dogovor` as not connected, and no tool works.
- [ ] After a new login and `claude --continue`, the tools work again.

An expired token and a deleted user are covered by the automated tests.

## No token or secret in the repo

Run these in the project folder, after the last commit. Every login token starts with `eyJ`.

```powershell
git grep -nIE "eyJ[A-Za-z0-9_-]{10,}"
git log -p main..HEAD | Select-String -Pattern "eyJ[A-Za-z0-9_-]{10,}"
git ls-files | Select-String -Pattern "\.env"
Select-String -Path .mcp.json -Pattern "Bearer", "key", "secret", "password"
```

- [ ] The first two commands find nothing.
- [ ] The third command shows only `.env.example` files.
- [ ] The fourth command finds only the line with `Bearer ${DOGOVOR_TOKEN}`.

## Structure

```powershell
git diff main --stat -- frontend backend/migrations .github
git diff main -- backend/requirements.txt
```

- [ ] The first command prints nothing.
- [ ] The second command shows `mcp==2.4.1` as the only new package.
- [ ] No tool deletes something, starts the n8n workflow, or has an argument for a user or a token.
- [ ] The tools use only functions from `services/`, and have no query of their own.
- [ ] The OpenAPI schema of the API is the same as on main.
- [ ] Context7 and Playwright are connected in Claude Code. Nothing in `backend/` or `frontend/` uses them.

## Scope and documents

- [ ] Nothing from Phase 8 or later is included, and nothing from "Out of scope" in `requirements.md`.
- [ ] `tech-stack.md`, `roadmap.md`, `README.md` and `CLAUDE.md` have the planned changes.
- [ ] Every new or changed step in `README.md` has been done and works, except the macOS/Linux commands. The README says that they are not tested yet. The Linux commands are tested in Phase 10. The macOS commands should work the same way, but they are not tested.
- [ ] There is one approved commit for each task group in `plan.md`.

## Cleanup

- [ ] Run the seed again, so that the demo data has no test records.

## On the pull request

The user pushes the branch and creates the pull request.

- [ ] The backend test job is green.
- [ ] The frontend build job is green.

## Phase 7 is done when

- [ ] An agent can list, create and update requests and search notes, with five tools, two of which write.
- [ ] Two freelancers never see or change each other's data.
- [ ] All tests pass.
- [ ] The pull request is merged.

After the merge, Phase 7 is marked ✅ in `roadmap.md` on the next branch, never directly on main.
