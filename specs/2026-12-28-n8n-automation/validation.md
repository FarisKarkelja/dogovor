# Phase 6 validation: n8n automation

Phase 6 can be merged when every box is checked. The decisions to compare with are in [requirements.md](requirements.md).

The user does the checks in n8n, DBeaver and the mailbox, because only the user knows the passwords. Claude does the automated checks and checks the files.

## Automated checks

- [ ] All tests pass locally on `dogovor_test`. Their number is the same as in Phase 5, because the backend does not change.
- [ ] The frontend build succeeds.

## Prepare the test accounts

Register two accounts in the app. The first one uses your own address. The second one uses the same address with `+two` before the `@`, so both emails arrive in the same inbox. Never write these addresses in a file of the project.

Give each account an invented client and project, and these requests with different titles:

| Due date | Status |
|---|---|
| yesterday | open |
| yesterday | in progress |
| yesterday | done |
| today | open |
| today + 7 | in progress |
| today + 8 | open |
| none | open |

In the first account, also add a request with the title `<img src=x onerror=alert(1)>`.

## Database user

Run these in DBeaver, connected to `dogovor_dev` as `n8n_reader`. Run each line on its own.

```sql
SELECT name, email FROM users;
```

- [x] This shows the users.

```sql
SELECT password_hash FROM users;
SELECT * FROM users;
SELECT description FROM requests;
SELECT content FROM notes;
INSERT INTO requests (project_id, title, description) VALUES (-1, 'x', 'x');
UPDATE requests SET status = 'done' WHERE id = -1;
DELETE FROM requests WHERE id = -1;
```

- [x] Each of these gives "permission denied". The last three would change nothing even if they were allowed.

```sql
SELECT table_name, column_name, privilege_type
FROM information_schema.column_privileges
WHERE grantee = 'n8n_reader'
ORDER BY table_name, column_name;
```

- [x] This lists exactly the 15 columns from `requirements.md`, all with `SELECT`.

## The email matches the app

Run the workflow by hand and compare on the same day.

- [ ] For both accounts, the three numbers are the same as on Home.
- [ ] The part "Overdue" has the same requests in the same order as "Overdue" on the Requests page.
- [ ] Today and today + 7 are in "Due in the next 7 days". Today + 8 and the one without a date are in "Later or no due date".
- [ ] The done request is missing, and every other request is there once.
- [ ] Client, project, due date, status and priority are the same as in the app.
- [ ] The title with `<img` shows as plain text.
- [ ] The email is easy to read on a phone and on a desktop.
- [ ] After the overdue requests of one account are done, its next email has no part "Overdue".

## Only own requests

- [ ] One run sends two emails, and each has only the requests of its own account.
- [ ] No email goes to an `@example.com` address.
- [ ] An account without unfinished requests gets no email, and the run is green.
- [ ] Run the seed, then run the query in DBeaver without the part `AND u.email NOT LIKE '%@example.com'`. Lejla has 3 overdue, 5 open and 2 in progress. Marko has 1, 1 and 1, and nothing from Lejla.

## Triggers

- [ ] A manual run works.
- [ ] A published schedule works: set the day and time a few minutes ahead and publish. The emails arrive without a click.
- [ ] A missed run is sent late: set the time a few minutes ahead, publish and run `docker stop n8n`. More than a minute after that time, run `docker start n8n`. The emails arrive once.
- [ ] The schedule is back on Monday 8:00 and published, before the export.

Monday 4 January 2027 is the first real run. The merge does not wait for it.

## Failures

- [ ] With a wrong host in the Postgres credential, the run is red and no email is sent.
- [ ] In "Send email", set "To" to `{{ $itemIndex === 0 ? 'not an address' : $json.email }}`. The second email still arrives, only once, and the run is red.
- [ ] Both changes are undone before the export.

## No secrets or real data

Run these in the project folder, after the export.

```powershell
Select-String -Path automations\* -Pattern "[\w.+-]+@[\w-]+\.\w+" -AllMatches
Select-String -Path automations\* -Pattern "password", "secret", "token", "pinData"
git ls-files | Select-String -Pattern "\.env"
```

- [ ] The first command finds nothing. The rule `%@example.com` in the query does not count as an address.
- [ ] The second command finds only the placeholder `replace-me` in the SQL file, and an empty `pinData` if n8n writes one.
- [ ] The third command shows only `.env.example` files.
- [ ] In `weekly-summary.json`, each credential has only an id and a name, and the name contains no email address.
- [ ] The committed file imports into n8n again without an error.

## Structure

```powershell
git diff main --stat -- backend frontend .github
```

- [ ] This prints nothing: no change in the app, the packages or the CI workflow.
- [ ] The workflow has no AI node.

## Scope and documents

- [ ] Nothing from Phase 7 or later is included, and nothing from "Out of scope" in `requirements.md`.
- [ ] `tech-stack.md`, `roadmap.md`, `README.md` and `CLAUDE.md` have the planned changes. No document still plans a folder `n8n/`.
- [ ] Every new or changed step in `README.md` has been done and works.
- [ ] There is one approved commit for each task group in `plan.md`.

## Cleanup

- [ ] The user has deleted the second test account in DBeaver. The first one stays, so that the Monday email has a receiver.

## On the pull request

The user pushes the branch and creates the pull request.

- [ ] The backend test job is green.
- [ ] The frontend build job is green.

## Phase 6 is done when

- [ ] The workflow emails the weekly summary of open and overdue requests.
- [ ] Its export is committed without secrets.
- [ ] All tests pass.
- [ ] The pull request is merged.

After the merge, Phase 6 is marked ✅ in `roadmap.md` on the next branch, never directly on main.
