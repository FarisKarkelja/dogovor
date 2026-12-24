# Phase 3 requirements: Authentication

## Goal

A freelancer can register, log in and log out. API routes and pages are protected, and tests prove it.

## In scope

- Endpoints to register, log in and read the logged-in user
- One shared check that later API routes use to find the logged-in user
- Argon2 password hashes, JWT access tokens and a limit on login attempts
- CORS for the calls that the frontend makes now
- A real password for the demo users in the seed
- Register and login pages, logout, a protected home page and a public status page
- Tests, `.env.example`, `README.md` and `CLAUDE.md`

## Out of scope

- Password reset, email verification, changing the password, and editing or deleting an account
- Refresh tokens, "remember me", login with Google or similar, and a second login step
- A list of cancelled tokens on the server. Logout deletes the token in the browser, as `tech-stack.md` says.
- A limit on registrations
- Roles and administrators
- Endpoints and pages for clients, projects, requests, notes and tags (Phases 4 and 5)
- Changes to the tables. The `users` table from Phase 2 already has every column, so there is no migration.

## API

| Endpoint | Login needed | Body | Success |
|---|---|---|---|
| `POST /api/auth/register` | no | `name`, `email`, `password` | 201 with `id`, `name`, `email` |
| `POST /api/auth/login` | no | `email`, `password` | 200 with `access_token` and `token_type` (`bearer`) |
| `GET /api/auth/me` | yes | none | 200 with `id`, `name`, `email` |

- Bodies are JSON. The password and its hash are never in a response.
- `GET /api/health`, register and login are the only public endpoints.

### Errors

| Situation | Code | `detail` |
|---|---|---|
| Email already registered, also with other capital letters | 409 | `This email is already registered.` |
| Wrong email or password | 401 | `Wrong email or password.` |
| Too many attempts | 429 | `Too many attempts. Try again in 15 minutes.` |
| Missing, expired or changed token, or its user was deleted | 401 | `Not authenticated` |
| Invalid data | 422 | a list with the field and message of each error |

- The 401 for a token is the same in every case, and has the header `WWW-Authenticate: Bearer`.
- **422 answers never repeat what was sent.** By default FastAPI puts the input in the answer, including a password. One handler for the whole API removes it.
- If two people register the same email at the same moment, the unique rule in the database decides, and the second one gets 409.
- Only the unique rule for the email becomes 409. Any other database error is never reported as a used email.

### Registration rules

| Field | Rules |
|---|---|
| `name` | 1 to 100 characters after spaces around it are removed, not blank, no NUL character (PostgreSQL cannot store it) |
| `email` | valid address, at most 254 characters, saved in lowercase |
| `password` | 15 to 128 characters, used exactly as typed, no rules about symbols or capital letters |

### How a protected route finds the user

One shared function, used by every protected route:

1. reads the token from the `Authorization: Bearer` header
2. checks the signature and the expiry time
3. loads the user with that id from the database, on every request
4. gives the user to the route, or answers 401

A deleted user is therefore refused immediately.

## Passwords and login

- Hashes are made with **argon2-cffi** and its default settings (Argon2id, RFC 9106).
- The login email is not sensitive to capital letters.
- A wrong password and an unknown email get the same answer. For an unknown email the API checks a dummy hash, so the answer does not come faster.
- Login does not check the minimum password length. A short password is only a wrong password. A password longer than 128 characters is refused with 422 before any hash is checked.

### Limit on attempts

- At most 5 failed attempts for one email in 15 minutes. After that, login answers 429, even with the right password, until the oldest attempt is 15 minutes old.
- Unknown emails are counted in the same way, so the limit does not reveal which emails exist.
- An attempt is counted before the password is checked, so many requests at the same moment cannot pass the limit. A successful login clears the count.
- The counts are in the memory of the backend, and old ones are removed.

### Accepted limits

- A restart clears the counts, and they work only with one server process.
- Someone who knows an email can block its login for 15 minutes.
- Registration shows that an email exists (409). Hiding this needs email verification, which is out of scope.

## Token

| Part | Value |
|---|---|
| `sub` | the user id, as text |
| `iat` | when it was created |
| `exp` | 8 hours later |

- It is signed with HS256, the only algorithm that is accepted. A token without `sub` or `exp` is refused.
- It has no name or email, because anyone who holds a token can read it.
- The key is `JWT_SECRET`, with at least 32 characters. If it is missing or shorter, the app does not start. The message names the variable and never shows the value.
- A new `JWT_SECRET` ends every login.

## CORS

- **Methods:** `GET` and `POST`. **Headers:** `Authorization` and `Content-Type`.
- Credentials stay off, because there are no cookies.
- The allowed addresses still come from `CORS_ORIGINS`.

## Seed

- `DEMO_PASSWORD` is the password of both demo users, with the same length rule as in registration. Each user gets their own hash.
- Only `seed.py` reads it. The app starts without it.
- If it is missing or has the wrong length, the seed stops before it changes anything. The message names the variable and never shows the value.
- The placeholder hash and its test are replaced. The demo records do not change.

## Frontend

| Address | Who | Content |
|---|---|---|
| `/login` | public | email, password, link to register |
| `/register` | public | name, email, password, link to login |
| `/` | logged in | welcome with the name and email, "Log out" |
| `/status` | public | the current status page, linked from the login page |

An unknown address opens `/`. A logged-in user who opens `/login` or `/register` goes to `/`.

### Behaviour

| When | What happens |
|---|---|
| Registration succeeds | The page calls login with the same details and opens `/`. If only that login fails, `/login` opens with "Your account was created. Log in." |
| The page is refreshed | A loading state shows while `GET /api/auth/me` checks the saved token, then the page opens |
| The API does not answer, or fails | An error with "Try again". The user stays logged in. |
| A protected call answers 401 | The token is deleted, and `/login` opens with "Your session has ended. Log in again." |
| "Log out" | The token is deleted and `/login` opens |
| Logout or 401 in one tab | Other open tabs go to `/login` too |
| The token changes in another tab | The user is loaded again, so a tab never shows one user's name with another user's token |

- **Token:** in `localStorage`, saved by the Zustand auth store. Only the token is saved. The user always comes from the API.
- **Calls:** all in `services/api.js`, which adds the token and handles the 401 in one place. A 401 from login is only a form error, not an ended session.
- **Forms:** labels, the right `autocomplete` values, a "Show password" checkbox, a disabled button while sending, and errors above the button. After an error the typed values stay.
- The register form checks the password length and shows a message. It never cuts a long password silently.

## Configuration

| File | New variable | Example value |
|---|---|---|
| `backend/.env` | `JWT_SECRET` | `replace-me` |
| `backend/.env` | `DEMO_PASSWORD` | `replace-me` |

- The example values are too short on purpose, so nothing runs with them.
- The user adds the real values. Claude never reads, prints or asks for them.
- The 8 hours, the length rules and the attempt limit are constants in the code, because they are not secrets and do not change between computers.
- Tests set invented values for both variables in `conftest.py`, before the app is imported. They win over `.env`, so tests and CI need no real secret and `tests.yml` does not change.

## Packages

| Package | Version | Why |
|---|---|---|
| argon2-cffi | 25.1.0 | password hashes |
| pyjwt | 2.15.1 | tokens, already in `tech-stack.md` |
| email-validator | 2.4.0 | needed by Pydantic's email type |
| react-router | 8.5.5 | pages, already in `tech-stack.md` |
| zustand | 5.1.1 | login state, already in `tech-stack.md` |

From version 8, React Router is one package, `react-router`. `react-router-dom` is not used.

## Changes to other documents

These are made in task group 1, after the user approves this spec.

- **`tech-stack.md`:**
  - Overview: add email-validator to the backend, and name argon2-cffi in the login row.
  - Backend: add 429 (too many login attempts) to the status codes. Add that 422 answers never repeat the input, and that CORS allows only the methods and headers in use.
  - Login and passwords: add the token content, the `JWT_SECRET` rule, the password length, the attempt limit, that the user is loaded on every request, and that the token is in `localStorage`. Link to this spec.
- **`roadmap.md`:** add each note from "Recorded for later phases" below to its phase, so that later specs find it.

`mission.md` does not change.

## Recorded for later phases

- **Phase 4:** every new route uses the shared login check. CORS gets the methods for update and delete.
- **Phase 9:**
  - the live app has its own `JWT_SECRET`
  - the backend runs as one process, because of the attempt limit
  - each login uses about 64 MB of memory for a moment, which matters on a small server
  - the frontend hosting answers every page address with `index.html`, so a refresh on `/login` works

## Context

- No open decision in `tech-stack.md` is due in this phase.
- The Phase 2 spec decided that registration asks for a name, and that the demo password comes from an environment variable.
- 15 characters is the current NIST and OWASP advice when a password is the only login step.
- 503 is only for the health endpoint. If the database is down, the other endpoints answer 500 and the frontend shows its error state.
- Checked on 24 December 2026: the installed FastAPI answers 401 for a missing token, and its 422 answers contain the input.

## Open questions

None.
