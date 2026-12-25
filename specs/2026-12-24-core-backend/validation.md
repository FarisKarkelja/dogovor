# Phase 4 validation: Core backend

Phase 4 can be merged when every box is checked. The decisions to compare with are in [requirements.md](requirements.md).

Claude checks with two invented accounts. Only the user logs in as a demo user, because only the user knows `DEMO_PASSWORD`.

## Automated checks

- [x] All tests pass locally on `dogovor_test`, including those from Phases 1 to 3.
- [x] Every test listed in [plan.md](plan.md) exists.
- [x] Every new endpoint answers 401 without a token, and has a test with another freelancer.
- [x] With one route removed from `test_ownership.py`, that test fails. Put the route back afterwards.
- [x] The test for a name with only invisible characters in registration is still there and passes.
- [x] The frontend build succeeds.

## API checks

Start the backend. Then use one PowerShell window in this order, because later steps use the earlier variables.

```powershell
$api = "http://localhost:8000/api"
$json = "Content-Type: application/json"

function New-Login($email) {
    $body = '{"name":"Phase Four","email":"' + $email + '","password":"an invented test password"}'
    $body | curl.exe -s -o NUL -H $json -d "@-" "$api/auth/register"
    $login = '{"email":"' + $email + '","password":"an invented test password"}'
    $token = ($login | curl.exe -s -H $json -d "@-" "$api/auth/login" | ConvertFrom-Json).access_token
    "Authorization: Bearer $token"
}

function Send-Json($login, $method, $path, $body) {
    $body | curl.exe -s -w "\n%{http_code}\n" -X $method -H $login -H $json -d "@-" "$api/$path"
}

function Get-Id($path) {
    (curl.exe -s -H $me "$api/$path" | ConvertFrom-Json)[0].id
}

$me = New-Login "phase4.check@example.com"
$other = New-Login "phase4.other@example.com"
```

**1. Create one of each**

```powershell
Send-Json $me POST "clients" '{"name":" Demo Bistro ","email":"Bistro@Example.com"}'
$client = Get-Id "clients"
Send-Json $me POST "clients/$client/projects" '{"name":"Demo website"}'
$project = Get-Id "clients/$client/projects"
Send-Json $me POST "tags" '{"name":"Bug"}'
$tag = Get-Id "tags"
Send-Json $me POST "projects/$project/requests" ('{"title":"Fix the menu","description":"It does not open.","due_date":"2026-01-01","tag_ids":[' + "$tag,$tag" + ']}')
$request = Get-Id "projects/$project/requests"
Send-Json $me POST "projects/$project/notes" '{"content":"The menu changes twice a year."}'
$note = Get-Id "projects/$project/notes"
```

- [x] 201 five times, with exactly the fields from `requirements.md`.
- [x] The client name has no spaces around it, and its email is in lowercase.
- [x] The request is `open` and `medium`, `overdue` is `true`, and the tag is there once.
- [x] `agreed_on` of the note is today.

**2. Update**

```powershell
Send-Json $me PATCH "requests/$request" '{"status":"done"}'
Send-Json $me PATCH "requests/$request" '{"status":"open","due_date":null,"tag_ids":[]}'
Send-Json $me PATCH "requests/$request" '{}'
Send-Json $me PATCH "requests/$request" '{"title":null}'
```

- [x] 200, `overdue` is `false`, and all other fields are the same as before.
- [x] 200, without a due date and tags.
- [x] 200, and nothing changed.
- [x] 422.

**3. Another freelancer**

```powershell
foreach ($path in "clients/$client", "projects/$project", "requests/$request", "notes/$note", "tags/$tag") {
    curl.exe -s -w "\n%{http_code}\n" -H $other "$api/$path"
    Send-Json $other PATCH $path '{}'
    curl.exe -s -w "\n%{http_code}\n" -X DELETE -H $other "$api/$path"
}
curl.exe -s -w "\n%{http_code}\n" -H $other "$api/requests/2147483647"
Send-Json $other POST "clients/$client/projects" '{"name":"Not allowed"}'
curl.exe -s -H $other "$api/requests"
curl.exe -s -w "\n%{http_code}\n" "$api/clients"
```

- [x] 404 for all 15 calls, for example with `{"detail":"Client not found."}`.
- [x] The answer for a request that does not exist is the same as for the request of the first account.
- [x] 404 for a new project under another freelancer's client.
- [x] `[]` for the list of all requests.
- [x] 401 without a token.

**4. A tag of another freelancer**

```powershell
Send-Json $other POST "tags" '{"name":"Bug"}'
$otherTag = (curl.exe -s -H $other "$api/tags" | ConvertFrom-Json)[0].id
Send-Json $me PATCH "requests/$request" ('{"title":"Changed","tag_ids":[' + "$tag,$otherTag" + ']}')
curl.exe -s -H $me "$api/requests/$request"
Send-Json $me POST "tags" '{"name":"BUG"}'
```

- [x] 201, because two freelancers can have the same tag.
- [x] 404 with `Tag not found.`, and the request still has its old title and no tags.
- [x] 409 with `You already have a tag with this name.`

**5. List of all own requests**

```powershell
Send-Json $me PATCH "requests/$request" '{"due_date":"2026-01-01"}'
curl.exe -s -H $me "$api/requests?status=open&status=in_progress&overdue=true"
curl.exe -s -H $me "$api/requests?status=done"
curl.exe -s -w "\n%{http_code}\n" -H $me "$api/requests?status=late"
```

- [x] The first list has the request, with the id and name of its project and client.
- [x] The second list is `[]`.
- [x] 422 for an unknown status.

**6. Bad input**

```powershell
Send-Json $me PATCH "clients/$client" '{"company":" "}'
Send-Json $me PATCH "clients/$client" '{"invented_field":"x"}'
Send-Json $me PATCH "clients/$client" '{"name":"a\u0000b"}'
Send-Json $me PATCH "clients/$client" '{"name":"\u180e"}'
curl.exe -s -w "\n%{http_code}\n" -H $me "$api/clients/2147483648"
```

- [x] 422 five times, and no answer contains `invented_field`.

**7. CORS**

```powershell
foreach ($method in "PATCH", "DELETE", "PUT") {
    curl.exe -s -o NUL -w "$method %{http_code}\n" -X OPTIONS -H "Origin: http://localhost:5173" -H "Access-Control-Request-Method: $method" -H "Access-Control-Request-Headers: authorization, content-type" "$api/clients/1"
}
```

- [x] 200 for `PATCH` and `DELETE`, and 400 for `PUT`.

**8. Delete, and cleanup**

```powershell
curl.exe -s -w "%{http_code}\n" -X DELETE -H $me "$api/clients/$client"
curl.exe -s -w "\n%{http_code}\n" -X DELETE -H $me "$api/clients/$client"
foreach ($path in "projects/$project", "requests/$request", "notes/$note", "tags/$tag") {
    curl.exe -s -w "\n%{http_code}\n" -H $me "$api/$path"
}
```

- [x] 204 without a body, then 404 for the second delete.
- [x] 404 for the project, request and note, and 200 for the tag.

Run this in DBeaver on `dogovor_dev`. It deletes only the two invented accounts:

```sql
DELETE FROM users WHERE email IN ('phase4.check@example.com', 'phase4.other@example.com');
```

- [x] `curl.exe -i "$api/health"` still returns 200 and `{"status": "ok", "database": "ok"}`.

## Checks by the user

This phase has no new pages. The user follows the README step for http://localhost:8000/docs as `lejla.demo@example.com`. Do this on the day of the seed, or run the seed first. The page needs internet.

- [x] All endpoints are listed, and after "Authorize" they work.
- [x] `GET /api/requests` shows 8 requests. The first ones are overdue, and the done one is last.
- [x] `GET /api/requests` with `overdue` set to `true` shows 3 requests.
- [x] As `marko.demo@example.com`, the same list has 3 other requests, and an id from Lejla's list gives 404.
- [x] Register, log in, log out and `/status` still work in the browser as in Phase 3.

## Database check

Run this in DBeaver on `dogovor_dev`. It only reads data.

```sql
SELECT count(*) AS wrong_links
FROM request_tags rt
JOIN requests r ON r.id = rt.request_id
JOIN projects p ON p.id = r.project_id
JOIN clients c ON c.id = p.client_id
JOIN tags t ON t.id = rt.tag_id
WHERE t.user_id <> c.user_id;
```

- [x] One row: 0.

## Structure

Run these in the project folder.

```powershell
Select-String -Path backend\app\services\*.py -Pattern "fastapi|starlette|status_code"
Select-String -Path backend\app\routers\*.py -Pattern "select\(|\.commit\("
git diff main --stat -- frontend backend/requirements.txt backend/migrations .github
```

- [x] Nothing in `services/` knows about HTTP.
- [x] No router has a query or saves something itself.
- [x] The third command prints nothing: no change in the frontend, packages, migrations or workflow.
- [x] `alembic check` finds no difference between the models and the migrations.
- [x] `app/auth.py` is gone. In its commit, the tests have only new imports and patch paths.
- [x] There is no repository layer, and there are no base classes for services or schemas.

## No secrets or real data

- [x] `git ls-files` shows no `.env` file, only `.env.example` files.
- [x] No real secret or demo password is in the code, the tests, the README or the specs.
- [x] The backend log contains no password, hash or token after the checks above.
- [x] Every name is invented, and every new email address in the tests and documents ends in `example.com`.

## Scope and documents

- [x] Nothing from Phase 5 or later is included, and nothing from "Out of scope" in `requirements.md`.
- [x] `tech-stack.md`, `roadmap.md`, `README.md` and `CLAUDE.md` have the planned changes.
- [x] Every new or changed step in `README.md` has been done and works.
- [x] There is one approved commit for each task group in `plan.md`.

## On the pull request

The user pushes the branch and creates the pull request.

- [ ] The backend test job is green.
- [ ] The frontend build job is green.

## Phase 4 is done when

- [x] The CRUD endpoints for clients, projects, requests, notes and tags are validated and tested.
- [x] Tests prove that one user can never read or change another user's data.
- [x] All tests pass.
- [ ] The pull request is merged.

After the merge, Phase 4 is marked ✅ in `roadmap.md` on the next branch, never directly on main.
