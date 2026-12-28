# Phase 6 plan: n8n automation

Branch: `feature/phase-6-n8n`

There are five task groups, done in this order, in one pull request. Each group ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

The backend and the frontend do not change. If the workflow needs something that is not in the database, the work stops and the user decides.

## Who does what

| Claude | The user |
|---|---|
| writes the SQL with a placeholder | sets the password and runs the SQL in DBeaver |
| writes the workflow file without credentials | imports it and adds the credentials in n8n |
| checks the exported file | tests, publishes and exports the workflow |
| | sets up Google Cloud and the Gmail sign-in, by hand in the browser |

Claude never opens the user's Google account, mailbox or n8n credentials, and never asks for a password, a token or the client secret. The user only says whether a step worked.

## 1. Spec and decisions

1. Write this spec folder.
2. In `roadmap.md`, mark Phase 5 as done and Phase 6 as in progress. In the Phase 5 `validation.md`, tick the last three boxes.
3. After the user approves the spec, make the changes to `tech-stack.md`, `roadmap.md` and `CLAUDE.md` that are listed in `requirements.md`. This includes the new folder name, `automations/` instead of `n8n/`.

**Finished when:** the user has approved the spec, and the other documents agree with it.

## 2. Gmail sign-in and read-only database user

The Gmail sign-in comes first, so that we know early if the university blocks it. The user does steps 1 to 3 alone.

1. In Google Cloud, in the project dogovor-n8n, the user:
   - enables the Gmail API
   - sets the audience to Internal
   - creates a client of the type web application, with the redirect address `http://localhost:5678/rest/oauth2-credential/callback`
2. In n8n, the user adds the Gmail credential: "Custom Scopes" on, with only `https://www.googleapis.com/auth/gmail.send`. Its name contains no email address.
3. In a small test workflow with a Manual trigger and a Gmail step, the user sends one test email to their own address, then tells Claude whether it arrived. The test workflow is not exported and can be deleted.
4. Write `automations/n8n_reader.sql`, with the placeholder `replace-me`.
5. The user copies it into DBeaver, connected to `dogovor_dev` as `postgres`, sets the password there and runs it. The password is never typed into the file in the project.
6. The user runs the checks under "Database user" in `validation.md`.

If the sign-in is blocked, or if `gmail.send` is not enough, the work stops after step 3 and Claude asks the user about the fallback in `requirements.md`.

**Finished when:** the test email has arrived, `n8n_reader` can read its 15 columns, and everything else gives "permission denied".

## 3. Workflow file

1. Write `automations/weekly-summary.json` with all steps and settings, without credentials.
2. Run the code of "Write emails" on its own with invented data: two freelancers, an empty part, a request without a due date, and a title such as `<img src=x onerror=alert(1)>`.

**Finished when:** the code gives the right subject and HTML, and the user can import the file in n8n and see every step.

## 4. Database credential, test and export

1. In n8n, the user adds the Postgres credential: host `host.docker.internal`, port `5432`, database `dogovor_dev`, user `n8n_reader`. Its name contains no email address.
2. In the imported workflow, the user chooses this credential in "Read unfinished requests" and the Gmail credential from group 2 in "Send email".
3. The user tests the workflow with `validation.md`, publishes it and exports it over the same file.
4. Claude compares the export with the file from group 3 and looks for secrets, addresses and pinned data.

**Finished when:** a manual run and a published schedule both send the right emails, and the export is clean.

## 5. Run instructions

1. Update `README.md`:
   - what works now and what is still planned
   - a new step 10, "Set up the weekly email": the container, the SQL, Google Cloud, the import, a test and publishing
   - "Update an older copy" and "If something goes wrong"
2. Update `CLAUDE.md`:
   - the folder `automations/`
   - how to change the workflow: change it in n8n, export it over the same file, and check it for secrets

`.github/workflows/tests.yml` needs no change.

**Finished when:** every new or changed step in `README.md` has been done and works.

## After the last group

Go through [validation.md](validation.md). Its results get their own approved commit, as in Phase 5. Then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
