# Phase 3 validation: Authentication

Phase 3 can be merged when every box is checked. The decisions to compare with are in [requirements.md](requirements.md).

Claude checks with an invented account. Only the user logs in as a demo user, because only the user knows `DEMO_PASSWORD`.

## Automated checks

- [x] All tests pass locally on `dogovor_test`, including those from Phases 1 and 2.
- [x] Registration, login, protected routes, the login limit, CORS and the seed have every test listed in [plan.md](plan.md).
- [x] Every `/api` route except health, register and login answers 401 without a token.
- [x] No answer contains a password or a hash.
- [x] The tests pass in a copy without `JWT_SECRET` and `DEMO_PASSWORD` in `.env`.
- [x] The frontend build succeeds.

## API checks

Start the backend. Then use one PowerShell window in this order, because later steps use the earlier variables.

```powershell
$api = "http://localhost:8000/api"
$json = "Content-Type: application/json"
$new = '{"name":"Phase Three","email":"phase3.check@example.com","password":"an invented test password"}'
$good = '{"email":"phase3.check@example.com","password":"an invented test password"}'
$wrong = '{"email":"phase3.check@example.com","password":"a wrong password"}'
$nobody = '{"email":"nobody@example.com","password":"a wrong password"}'
```

**1. Register**

```powershell
$new | curl.exe -i -H $json -d "@-" "$api/auth/register"
$new.Replace("phase3", "PHASE3") | curl.exe -i -H $json -d "@-" "$api/auth/register"
$new.Replace("an invented test password", "too short") | curl.exe -i -H $json -d "@-" "$api/auth/register"
```

- [x] 201 with `id`, `name` and `email`, and nothing else.
- [x] 409.
- [x] 422, and the answer does not contain `too short`.

**2. Log in**

```powershell
$good | curl.exe -s -o NUL -w "%{http_code}\n" -H $json -d "@-" "$api/auth/login"
$wrong | curl.exe -i -H $json -d "@-" "$api/auth/login"
$nobody | curl.exe -i -H $json -d "@-" "$api/auth/login"
```

- [x] 200.
- [x] 401 twice, with the same body.

**3. Protected route**

```powershell
$token = ($good | curl.exe -s -H $json -d "@-" "$api/auth/login" | ConvertFrom-Json).access_token
curl.exe -i -H "Authorization: Bearer $token" "$api/auth/me"
curl.exe -i "$api/auth/me"
curl.exe -i -H "Authorization: Bearer ${token}x" "$api/auth/me"
```

- [x] 200 with the invented account.
- [x] 401 without a token.
- [x] 401 with a changed token, with the same body.

**4. Too many attempts**

```powershell
$many = $nobody.Replace("nobody", "many.attempts")
1..6 | ForEach-Object { $many | curl.exe -s -o NUL -w "%{http_code}\n" -H $json -d "@-" "$api/auth/login" }
```

- [x] 401 five times, then 429.

**5. CORS**

```powershell
curl.exe -i -X OPTIONS -H "Origin: http://localhost:5173" -H "Access-Control-Request-Method: POST" -H "Access-Control-Request-Headers: content-type" "$api/auth/login"
curl.exe -i -X OPTIONS -H "Origin: http://example.com" -H "Access-Control-Request-Method: POST" "$api/auth/login"
curl.exe -i -X OPTIONS -H "Origin: http://localhost:5173" -H "Access-Control-Request-Method: DELETE" "$api/auth/login"
```

- [x] 200, with `access-control-allow-origin: http://localhost:5173`.
- [x] 400 for the other address, without that header.
- [x] 400 for `DELETE`.

**6. Deleted user, and cleanup**

Run this in DBeaver on `dogovor_dev`. It deletes only the invented account:

```sql
DELETE FROM users WHERE email = 'phase3.check@example.com';
```

```powershell
curl.exe -i -H "Authorization: Bearer $token" "$api/auth/me"
curl.exe -i "$api/health"
```

- [x] 401, although the token has not expired.
- [x] Health still returns 200 and `{"status": "ok", "database": "ok"}`.

## Settings and seed

The user does these checks, because they change `backend/.env`. Put the real values back afterwards.

- [x] With `JWT_SECRET=replace-me` the backend does not start. The message names the variable and does not show the value.
- [x] With `DEMO_PASSWORD=replace-me` the backend starts, but the seed stops with a clear message, and the demo data is still there.
- [x] With the real values the seed runs twice with the same counts as in Phase 2.

## UI checks

Check every page at 375 px and at a desktop width. Nothing is cut off, and the page does not scroll sideways.

**Register and log in**

- [x] `/` without a login opens `/login`.
- [x] A new account goes straight to `/`, which shows its name and email.
- [x] A used email, a short password and an invalid email each show a clear error, and the typed values stay.
- [x] A wrong login shows "Wrong email or password." and no message about an ended session.
- [x] The sixth wrong login shows the message about too many attempts.
- [x] Both demo users can log in with `DEMO_PASSWORD`.
- [x] "Show password" works on both forms, and the button is disabled while sending.

**Session**

- [x] After a refresh on `/` the user is still logged in. With a slow network, the loading state shows first.
- [x] `/login` and `/register` open `/` when the user is logged in.
- [x] "Log out" opens `/login`, and the browser's back button does not show the home page again.
- [x] With two tabs open, logout in one also logs out the other.
- [x] After a login with another account in one of these tabs, the other tab shows the new name and email, never the old ones.
- [x] After one character of the token is changed in the browser tools (Application, Local storage), a refresh opens `/login` with "Your session has ended. Log in again."
- [x] Local storage contains the token, but no name, email or password.

**Errors and status**

- [x] With the backend stopped, login shows an error, and a refresh on `/` shows an error with "Try again". After the backend starts, "Try again" works without a new login.
- [x] `/status` works without a login and still shows its states from Phase 1.
- [x] An unknown address opens `/`, or `/login` without a login.

## README from a fresh clone

Stop the running app first, so the ports are free. Clone the branch from the local project folder into a new folder outside the project. No push is needed. The clone uses the same databases, and nothing has to be emptied, because this phase has no migration.

- [x] Following only the README, the user creates both secrets, the seed runs, the tests pass and a demo user can log in.
- [x] The clone is deleted, because it contains `.env` files.

## No secrets or real data

- [x] `git ls-files` shows no `.env` file, only `.env.example` files, and those contain only placeholder values.
- [x] No real secret or demo password is in the code, the tests, the workflow, the README or the specs. The test values are invented.
- [x] The backend log contains no password, hash or token after the checks above.
- [x] Every email address ends in `example.com`.

## Scope and documents

- [x] Nothing from Phase 4 or later is included, and nothing from "Out of scope" in `requirements.md`.
- [x] There is no new migration, and `alembic check` finds no difference.
- [x] The only new packages are the five in `requirements.md`.
- [x] `tech-stack.md`, `roadmap.md`, `README.md` and `CLAUDE.md` have the planned changes.
- [x] There is one approved commit for each task group in `plan.md`.

## On the pull request

The user pushes the branch and creates the pull request.

- [ ] The backend test job is green, without any secret in GitHub.
- [ ] The frontend build job is green.

## Phase 3 is done when

- [x] Register, log in and log out work.
- [x] API routes and pages are protected.
- [x] All tests pass.
- [ ] The pull request is merged.

After the merge, Phase 3 is marked ✅ in `roadmap.md` on the next branch, never directly on main.
