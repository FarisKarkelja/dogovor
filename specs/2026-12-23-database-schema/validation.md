# Phase 2 validation: Database schema

Phase 2 can be merged when every box is checked. The design to compare with is in [requirements.md](requirements.md).

## Automated checks

- [x] All tests pass locally on `dogovor_test`, including those from Phase 1.
- [x] The migrations go up, down and up again. At base, only Alembic's own table is left.
- [x] The models and migrations match (`alembic check`).
- [x] Every CHECK, NOT NULL and unique rule has a test that tries a bad value.
- [x] Every default has a test, including `status`, `priority`, `agreed_on` and the timestamps.
- [x] `agreed_on` is today's date in the database when it is left out, refuses NULL, and accepts both an earlier and a future date.
- [x] Every row of the "What a delete removes" table has a test.
- [x] The seed gives the same counts when it runs twice, gives every note a different `agreed_on` that is not in the future, and does not touch another user.

## API checks

This phase adds no endpoints. The tests for a missing login and for another freelancer's data start with the phases that add them.

- [x] With the app running, `curl.exe -i http://localhost:8000/api/health` still returns 200 and `{"status": "ok", "database": "ok"}`.

## README from a fresh clone

The clone uses the same `dogovor_dev` database, so empty it first. Then the README steps really create everything from nothing.

1. Stop the running app, so the ports are free.
2. In the project's `backend` folder, run `.\.venv\Scripts\python -m alembic downgrade base`. **This deletes every table and all data in `dogovor_dev`.**
   - [x] In DBeaver, only the table `alembic_version` is left, and it is empty.
3. Clone the branch from the local project folder into a new folder outside the project. No push is needed.
   - [x] Following only the README, the tables and demo data are created, the tests pass and the app runs. The role and databases already exist, so those steps are only read.
4. Do the DBeaver checks below, on the same day.
5. Delete the clone.
   - [x] The clone is deleted, because it contains `.env` files.

## DBeaver checks

Connect to `dogovor_dev` and refresh it. Every query only reads data.

- [x] The diagram of the `public` schema has the same tables, columns, types and relationships as the one in `requirements.md`. DBeaver also shows `alembic_version`, which belongs to Alembic.

Run each query in the SQL editor.

**1. Tables**

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
```

- [x] 8 rows: `alembic_version`, `clients`, `notes`, `projects`, `request_tags`, `requests`, `tags`, `users`.

**2. Delete rules**

```sql
SELECT constraint_name, delete_rule
FROM information_schema.referential_constraints
WHERE constraint_schema = 'public'
ORDER BY constraint_name;
```

- [x] 7 rows, and every `delete_rule` is `CASCADE`.

**3. CHECK rules**

```sql
SELECT conrelid::regclass::text AS table_name, count(*) AS checks
FROM pg_constraint
WHERE contype = 'c' AND connamespace = 'public'::regnamespace
GROUP BY 1
ORDER BY 1;
```

- [x] 6 rows: clients 5, notes 1, projects 2, requests 4, tags 1, users 4. That is 17 in total.

**4. Indexes**

```sql
SELECT indexname
FROM pg_indexes
WHERE schemaname = 'public' AND tablename <> 'alembic_version'
ORDER BY indexname;
```

- [x] 14 rows: 7 that start with `pk_`, 5 that start with `ix_`, and `uq_tags_user_id_lower_name` and `uq_users_email`.

**5. Number of demo records**

```sql
SELECT
  (SELECT count(*) FROM users) AS users,
  (SELECT count(*) FROM clients) AS clients,
  (SELECT count(*) FROM projects) AS projects,
  (SELECT count(*) FROM requests) AS requests,
  (SELECT count(*) FROM notes) AS notes,
  (SELECT count(*) FROM tags) AS tags,
  (SELECT count(*) FROM request_tags) AS request_tags;
```

- [x] One row: 2, 4, 5, 11, 8, 7, 12.

**6. Overdue requests, calculated**

```sql
SELECT u.email, count(*) AS overdue
FROM requests r
JOIN projects p ON p.id = r.project_id
JOIN clients c ON c.id = p.client_id
JOIN users u ON u.id = c.user_id
WHERE r.due_date < CURRENT_DATE AND r.status <> 'done'
GROUP BY u.email
ORDER BY u.email;
```

- [x] 2 rows: `lejla.demo@example.com` 3 and `marko.demo@example.com` 1. The numbers can grow if the seed ran on an earlier day.

**7. Agreement dates**

```sql
SELECT
  count(*) AS notes,
  count(DISTINCT agreed_on) AS different_dates,
  count(*) FILTER (WHERE agreed_on > CURRENT_DATE) AS in_the_future
FROM notes;
```

- [x] One row: 8, 8, 0.

**8. Many-to-many**

```sql
SELECT
  (SELECT count(*) FROM (
    SELECT request_id FROM request_tags GROUP BY request_id HAVING count(*) > 1
  ) AS a) AS requests_with_several_tags,
  (SELECT count(*) FROM (
    SELECT tag_id FROM request_tags GROUP BY tag_id HAVING count(*) > 1
  ) AS b) AS tags_on_several_requests;
```

- [x] One row: 3, 5.

**9. Links between two freelancers**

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

## No secrets or real data

- [x] `git ls-files` shows no `.env` file, only `.env.example` files.
- [x] No password or connection string is in `alembic.ini`, the migrations or the seed.
- [x] The demo data is invented, and every email address ends in `example.com`.

## Scope and documents

- [x] Nothing from Phase 3 or later is included: no endpoints, login, Argon2 or frontend changes.
- [x] Alembic is the only new package.
- [x] `mission.md`, `tech-stack.md` and `roadmap.md` have the changes listed in `requirements.md`.
- [x] The new commands in `CLAUDE.md` work.
- [x] There is one approved commit for each task group in `plan.md`.

## On the pull request

The user pushes the branch and creates the pull request.

- [x] The backend test job is green. It runs the migrations on a new, empty PostgreSQL 18 database.
- [x] The frontend build job is green.

## Phase 2 is done when

- [x] `users`, `clients`, `projects`, `requests`, `notes`, `tags` and `request_tags` are created by Alembic migrations.
- [x] There is seed data, and there are tests.
- [x] Requests and tags are many-to-many.
- [x] The pull request is merged.

After the merge, Phase 2 is marked ✅ in `roadmap.md` on the next branch, never directly on main.
