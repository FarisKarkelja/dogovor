# Phase 4 plan: Core backend

Branch: `feature/phase-4-core-backend`

There are nine task groups, done in this order, in one pull request: first the structure (2), then one record type at a time (3 to 8). Tags come before requests, because a request needs existing tags. Each group ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

## 1. Spec and decisions

1. Write this spec folder.
2. In `roadmap.md`, mark Phase 3 as done and Phase 4 as in progress. In the Phase 3 `validation.md`, tick the last three boxes.
3. After the user approves the spec, make the changes to `tech-stack.md` and `roadmap.md` that are listed in `requirements.md`.

**Finished when:** the user has approved the spec, and the other documents agree with it.

## 2. Split auth.py into layers

This group changes only where the code is, not what it does.

1. Add the folders `routers/`, `schemas/` and `services/`, then move the parts of `app/auth.py`:

| Part | New place |
|---|---|
| the three routes | `routers/auth.py` |
| input and answer models | `schemas/auth.py` |
| name and email rules | `schemas/fields.py` |
| saving a user, checking a login, finding the user of a token | `services/auth.py` |
| reading the `Authorization` header, `CurrentUser` | `dependencies.py` |

2. Move the name rule as it is, with the check for a visible character. Registration already has this fix and its test, and the test stays.
3. Add `services/errors.py` and the shared handler in `main.py`, for 401, 409 and 429.
4. Delete `app/auth.py`. In the tests, change only imports and patch paths.
5. Update the path of `CurrentUser` in `CLAUDE.md`.

**Finished when:** the same tests pass as before, with the same number. The diff of `backend/tests/` has only imports and patch paths, and the OpenAPI schema of the app is the same before and after.

## 3. Clients and the shared parts

1. Add the shared types to `schemas/fields.py`: text with a maximum length, long text and record id.
2. Add `services/ownership.py` with the shared query, finding one record, and the lock.
3. Add the "not found" error to the shared handler. Remove the name of an unknown field from 422 answers.
4. Add the schemas, service and routes for clients.
5. Allow `PATCH` and `DELETE` in CORS.
6. Add test helpers: two freelancers, and calls as one of them with a real token.
7. Add tests for clients:
   - create, list, read, update and delete, with exactly the fields from `requirements.md`
   - text is trimmed and the email is saved in lowercase
   - the order of the list, also with small and capital letters and with two equal names
   - `PATCH`: a missing field stays, `null` empties an optional field and gives 422 for `name`, `{}` changes nothing
   - for every field: blank, only spaces, only invisible characters, NUL, an unpaired surrogate, a wrong type and one character too many give 422, and the longest value is accepted
   - an unknown field, also `user_id`, gives 422, and the answer does not contain its name
   - the ids 0, -1, 2147483648, a number with 5,000 digits and `abc` give 422
   - a body that is not UTF-8 gives 400
   - deleting a client removes everything under it and nothing else, and a second delete gives 404
   - a client that is deleted while a `PATCH` waits gives 404
   - a client that is deleted right after a `POST` or `PATCH` is saved still gives 201 or 200, with the saved fields
8. Add `test_ownership.py`, for all routes in the OpenAPI schema of the app:
   - every route with an id in the address is called with another freelancer's record. The answer is the same 404 as for a missing record, and no row in the database changes.
   - every list shows only own records, and a new record belongs to the logged-in freelancer
   - a protected route without an entry in this test makes it fail
9. Change the CORS tests: `PATCH` and `DELETE` are allowed, and `PUT` is refused.

**Finished when:** all tests pass, including those from Phases 1 to 3.

## 4. Projects

1. Add the schemas, service and routes for projects.
2. Add tests:
   - the same kinds of tests as for clients, with the fields and order of projects
   - a list shows only the projects of that client
   - `client_id` in a body gives 422, so a project cannot move
   - a client that is deleted while a project is being created gives 404, and no project is saved

**Finished when:** all tests pass, and every project route is in `test_ownership.py`.

## 5. Tags

1. Add the schemas, service and routes for tags.
2. Add tests:
   - the same kinds of tests as for clients, with the fields and order of tags
   - creating "bug" when "Bug" exists gives 409, and so does renaming another tag to it
   - "bug" can be changed to "Bug" on the same tag, and two freelancers can each have "Bug"
   - two calls that create the same name at the same moment give 201 and 409
   - another database error is not reported as a used name
   - deleting a tag removes it from its requests, and the requests stay

**Finished when:** all tests pass, and every tag route is in `test_ownership.py`.

## 6. Requests

1. Add the schemas, service and routes for requests in a project, with overdue, the order and the tags.
2. Add tests:
   - the same kinds of tests as for clients, with the fields of requests
   - the defaults of status and priority, and every allowed value. An unknown value, also `overdue`, gives 422.
   - overdue for yesterday, today, tomorrow and no due date, each with every status, compared with the date of the database
   - `overdue` in a body gives 422
   - the order: not done before done, the earliest due date first, no due date last, then `id`
   - tags: set, replace, remove all, missing changes nothing, the same id twice counts once, shown from A to Z
   - a missing tag and another freelancer's tag give the same 404. Nothing is saved, also when other fields in the same call are right.
   - 50 ids are accepted and 51 are refused, also when they are the same id
   - two calls that add the same tag at the same moment both give 200, and there is one link
   - a tag that is deleted while it is being linked gives 404
   - a tag that is deleted while a `PATCH` with `"tag_ids": []` removes it gives 200, and no link is left
   - a request that is deleted while one of its tags is being deleted gives 204, and the request and its links are gone
   - a list with many requests needs no extra query for each request

**Finished when:** all tests pass, and every request route is in `test_ownership.py`.

## 7. List of all own requests

1. Add `GET /api/requests` with the project and client of each request and both filters.
2. Add tests:
   - requests from several clients and projects are in one list, in the same order as in a project, with the right names
   - no filter, each status, two statuses, overdue true and false, and both filters together
   - an unknown status and a wrong value for overdue give 422
   - another freelancer's requests are never in the list, with every filter
   - with the demo data, `?overdue=true` gives 3 requests for the first demo user and 1 for the second

**Finished when:** all tests pass.

## 8. Notes

1. Add the schemas, service and routes for notes.
2. Add tests:
   - the same kinds of tests as for clients, with the fields of notes
   - a missing `agreed_on` is the date of the database, `null` gives 422, and an earlier and a future date are accepted
   - the order: the newest `agreed_on` first, then the newest note

**Finished when:** all tests pass, and all 26 new endpoints are in `test_ownership.py`.

## 9. Run instructions

1. Update `README.md`:
   - what works now
   - a short step to try the API at http://localhost:8000/docs: log in with the login endpoint, copy the token, click "Authorize"
   - how to update an older copy that already has login: get the new code and restart the backend. There is no new package, variable or migration.
   - the new number of tests
2. Update `CLAUDE.md`:
   - the three layers and what belongs in each one
   - every query for a freelancer's records goes through `services/ownership.py`
   - the shared field rules are in `schemas/fields.py`
   - a new route must be added to `backend/tests/test_ownership.py`

`.github/workflows/tests.yml` needs no change.

**Finished when:** every new or changed step in `README.md` has been done and works.

## After the last group

Go through [validation.md](validation.md), then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
