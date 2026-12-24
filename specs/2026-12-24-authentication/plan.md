# Phase 3 plan: Authentication

Branch: `feature/phase-3-authentication`

There are eight task groups, done in this order, in one pull request: first the API (2 to 5), then the pages (6 and 7). Each group ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

## 1. Spec and decisions

1. Write this spec folder.
2. After the user approves the spec, make the changes to `tech-stack.md` and `roadmap.md` that are listed in `requirements.md`.

**Finished when:** the user has approved the spec, and the other documents agree with it.

## 2. Registration

1. Add argon2-cffi and email-validator to `requirements.txt` with exact versions, and install them.
2. Add one database session per request in `app/database.py`.
3. Add `app/security.py` with the length rule and the functions to hash and check a password.
4. Add `app/auth.py` with `POST /api/auth/register`, and include it in `app/main.py`.
5. Add the handler that removes the input from 422 answers.
6. Add a test client that uses the rolled-back session from Phase 2, so API tests leave nothing behind.
7. Add tests:
   - 201 with exactly `id`, `name` and `email`; the saved hash is Argon2id and matches the password
   - the name is trimmed, the email is saved in lowercase, the password is not changed
   - 409 for the same email, also with other capital letters
   - two registrations of the same email at the same moment, where the database rule decides: one gets 201, the other 409, and only one user is saved
   - 422 for every rule, with passwords of 14 and 129 characters refused, and 15 and 128 accepted
   - a 422 answer never contains the password, also when another field is wrong

**Finished when:** all tests pass, including those from Phases 1 and 2.

## 3. Login and protected routes

1. Add pyjwt, and `JWT_SECRET` in the settings and `.env.example`. Set a test value in `conftest.py`.
2. **The user adds their own `JWT_SECRET` to `backend/.env`.** From here on, every backend command needs it.
3. Add the functions to create and read a token, `POST /api/auth/login`, the shared login check and `GET /api/auth/me`.
4. Add tests:
   - login returns a token with only `sub`, `iat` and `exp`, valid for 8 hours; capital letters in the email do not matter
   - a wrong password and an unknown email give the same answer, and both check one hash
   - a password of 129 characters gives 422 and no hash is checked, while a short one gives the normal 401
   - `/me` returns the right user, and two users each get only their own data
   - the same 401 for: no token, another scheme, random text, a changed token, another secret, no signature, expired, no `sub`, no `exp`, a deleted user
   - every `/api` route except health, register and login answers 401 without a token
   - a missing or short `JWT_SECRET` stops the app, and the message does not show the value

**Finished when:** all tests pass, and login works on the running app with an invented account.

## 4. Login limit and CORS

1. Add the attempt limit. It is cleared before each test.
2. Allow the CORS methods and headers from `requirements.md`.
3. Add tests, with a changed clock instead of waiting:
   - 5 wrong attempts give 401, and the next gives 429, even with the right password
   - an unknown email is limited in the same way, and another email is not affected
   - after 15 minutes login works again, and a successful login clears the count
   - the browser's CORS check passes for `GET` and `POST` with both headers, and fails for another address, method or header

**Finished when:** all tests pass.

## 5. Seed

1. Add `DEMO_PASSWORD` to `.env.example`, and a test value in `conftest.py`.
2. Read and check it in `seed.py`, before the database is touched. Replace the placeholder with a real hash for each demo user.
3. Change `test_no_real_addresses_and_no_login`: the demo password matches both hashes, a wrong one does not, and the hashes are different.
4. Add tests:
   - a missing, too short or too long value stops the seed, changes nothing and does not show the value
   - a demo user can log in through the API
   - the app starts without `DEMO_PASSWORD`
5. **The user adds their own `DEMO_PASSWORD` to `backend/.env`,** and runs the seed.

**Finished when:** all tests pass, and the user can log in as a demo user.

## 6. Login page and protected pages

1. Add react-router and zustand with exact versions.
2. Add the auth store, which saves only the token and follows changes from other tabs. When the token changes in another tab, the old user is removed and loaded again from the API.
3. Extend `services/api.js` with the login and `/me` calls, the token header and the shared 401 handling.
4. Move the current page to `/status` without changing how it works. Add the login page, the protected home page and logout.
5. Add the loading and error states for the check after a refresh.

**Finished when:** login, refresh, logout, a 401 and two tabs work as in `requirements.md`, and the build succeeds.

## 7. Register page

1. Add the register call and page, with the automatic login after it.
2. Show the 409 and 422 errors in the form, next to the field where possible.

**Finished when:** a new account can be created and used in the browser, and the build succeeds.

## 8. Run instructions

1. Update `README.md`:
   - how to create a random `JWT_SECRET` and choose a `DEMO_PASSWORD`, with only letters, numbers and hyphens so it needs no quotes in `.env`
   - for an existing copy: install the new packages and add the two variables
   - how to log in as a demo user, by email address only
   - running the seed again gives the demo users new ids, so anyone logged in as a demo user must log in again
   - what works now, the first page that opens, `/status` and the new number of tests
   - what to do when a variable is missing or too short
2. Update `CLAUDE.md`: new API routes use the shared login check, and a public route must be added to the list in its test.

`.github/workflows/tests.yml` needs no change, because the tests set their own values.

**Finished when:** every new or changed command in `README.md` has been run and works.

## After the last group

Go through [validation.md](validation.md), then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
