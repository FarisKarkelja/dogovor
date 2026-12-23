# Phase 2 plan: Database schema

Branch: `feature/phase-2-database-schema`

There are six task groups, done in this order, in one pull request. Each group ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

## 1. Spec and decisions

1. Write this spec folder.
2. In `roadmap.md`, mark 1b as done and Phase 2 as in progress. In the Phase 1 `validation.md`, tick the last three boxes.
3. After the user approves the spec, make the changes to `tech-stack.md`, `roadmap.md` and `mission.md` that are listed in `requirements.md`.

**Finished when:** the user has approved the spec, and the other documents agree with it.

## 2. Alembic setup

1. Add Alembic to `requirements.txt` with its exact version, and install it.
2. Add `app/models.py` with the base class, the naming pattern for constraints, and the shared `id` and timestamp columns.
3. Add `alembic.ini` and the `backend/migrations/` folder.
4. Add the test setup:
   - before the first database test, migrate `dogovor_test` down to base and up to head, so it never has an old schema
   - each test runs in a transaction that is rolled back, so tests do not affect each other

Two points to get right:

- `migrations/env.py` reuses `engine` from `app/database.py`. Putting the URL in Alembic's own config would break on passwords with `%` codes, which the README tells people to use.
- Alembic's logging setup must keep existing loggers on. Otherwise the log test in `tests/test_health.py` fails.

**Finished when:** `alembic current` runs on `dogovor_dev` without an error, and all Phase 1 tests still pass.

## 3. First migration: users, clients and projects

1. Add the three models. Relationships leave deletes to the database.
2. Create the migration, then read it line by line and correct it.
3. Add tests:
   - every CHECK and NOT NULL rule refuses a bad value, and optional columns accept NULL
   - the user email is unique, while client and project names can repeat
   - timestamps are filled in, and `updated_at` changes on an update
   - deleting a user, client or project removes what is under it and nothing else
   - migrations go up, down and up again, and only Alembic's own table is left at base
   - models and migrations match (`alembic check`)

Alembic does not compare the text of CHECK rules, so only the tests prove that they are right.

**Finished when:** all tests pass, and the migration has run on `dogovor_dev`.

## 4. Second migration: requests, notes, tags and request_tags

1. Add the four models, with the many-to-many relationship between requests and tags.
2. Create the migration, then read it line by line and correct it. Notes include `agreed_on`.
3. Add tests:
   - every CHECK and NOT NULL rule refuses a bad value, and `due_date` accepts NULL
   - status defaults to `open` and priority to `medium`
   - `agreed_on` is today's date in the database when it is left out, refuses NULL, and accepts both an earlier and a future date
   - "Bug" and "bug" cannot both exist for one freelancer, but two freelancers can each have "Bug"
   - a request can have several tags, a tag can be on several requests, and the same link cannot be added twice
   - every row of the "What a delete removes" table is true
4. Check that the migration tests from group 3 also cover this migration, and that `alembic check` accepts the index on `lower(name)`.

**Finished when:** all tests pass, and the migration has run on `dogovor_dev`.

## 5. Seed

1. Add `backend/seed.py` with the demo data from `requirements.md`. It prints how many records it created.
2. Add tests:
   - the counts match the table in `requirements.md`, and are the same after a second run
   - another user and their records are not touched
   - the number of overdue requests is right for each demo user
   - every note has a different `agreed_on`, and none is in the future
   - every email ends in `example.com`, and `password_hash` is the placeholder

**Finished when:** all tests pass, and the seed has run twice on `dogovor_dev` with the same counts.

## 6. Run instructions

1. Update `README.md`:
   - a step to create the tables and add the demo data, before the app is run
   - what works now
   - the new number of tests
   - what to do when a table does not exist
2. Update `CLAUDE.md`:
   - the commands to migrate, go back, create a migration and seed, instead of the line that says there is no migrate command
   - tags belong to a freelancer, in the data model

`.github/workflows/tests.yml` needs no change, because the tests run the migrations themselves.

**Finished when:** every new command in `README.md` and `CLAUDE.md` has been run and works.

## After the last group

Go through [validation.md](validation.md), then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
