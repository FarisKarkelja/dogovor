# Phase 6 requirements: n8n automation

## Goal

Every Monday morning, each freelancer gets one email with only their own unfinished requests: what is late, what is due this week and what comes later. An n8n workflow reads the requests from the Dogovor database and sends the emails. Its export is in the repo without secrets.

## In scope

- A read-only database user, `n8n_reader`
- One workflow with a Schedule and a Manual trigger, which sends one email per freelancer
- `automations/n8n_reader.sql` and `automations/weekly-summary.json`
- `README.md`, `CLAUDE.md`, `tech-stack.md` and `roadmap.md`

## Out of scope

- Changes in `backend/` or `frontend/`, migrations and new packages
- AI models or agents in the workflow. AI comes in Phase 8.
- Running n8n for the live app (Phase 9)
- A setting to turn the email off, a link to the app, and an email about failed runs
- An automated test of the workflow. It is checked by hand with [validation.md](validation.md).

## Decisions

| Topic | Decision | Reason |
|---|---|---|
| n8n | Runs locally in Docker, container `n8n`, http://localhost:5678 | no npx and no n8n Cloud |
| Reading | Directly from the database, as `n8n_reader` | no login token that ends after 8 hours, and no change in the app |
| Open | Every request that is not done, so open and in progress | a request in progress still has to be finished |
| Parts | Overdue, Due in the next 7 days, Later or no due date | it answers "what must I do this week" |
| Schedule | Monday 8:00 in `Europe/Sarajevo`. A missed run is sent late. | the start of the work week, also if the computer was off at 8:00 |
| Sending | Gmail node with Google OAuth. The Google app is Internal, in the project dogovor-n8n. | no sign-in every 7 days, and no password in n8n |
| Nothing to report | No email | no empty emails, and no extra step |
| Demo accounts | Addresses that end in `@example.com` are skipped | they cannot receive email |

## Which requests are in the email

- Only requests that are not `done`, and only from the freelancer's own clients.
- **Overdue** is the same rule as in `backend/app/services/requests.py`: the due date is before `CURRENT_DATE`, and the status is not `done`. Due today is not overdue. Without a due date, a request is never overdue.
- **Due in the next 7 days** is from today up to and including today + 7.
- **Later or no due date** has all others.
- Each request is in exactly one part. Within a part, the order is the same as in the app: by due date, then by id, with no due date last.
- The three numbers, overdue, open and in progress, are counted as on Home. A late request with the status open counts in both overdue and open.

"Today" is the date of the database, as in the app. The app and the Postgres node of n8n set no time zone of their own, so both use the one of the PostgreSQL server.

## Database user

`n8n_reader` can read exactly these 15 columns and nothing else:

| Table | Columns |
|---|---|
| `users` | `id`, `name`, `email` |
| `clients` | `id`, `user_id`, `name` |
| `projects` | `id`, `client_id`, `name` |
| `requests` | `id`, `project_id`, `title`, `status`, `priority`, `due_date` |

So it cannot read password hashes, descriptions, notes or tags, and it cannot change anything.

`automations/n8n_reader.sql` has two parts:

1. Create the user, with the placeholder `replace-me` as its password. This runs once.
2. Give the rights: connect to `dogovor_dev`, use the schema `public`, and one `GRANT SELECT (columns)` line for each table. PostgreSQL allows the first two by default, but with them the file also works on a stricter server. This part can run again. It has to run again when the tables were created again, for example after a migration downgrade.

It is not a migration, because a user belongs to the whole PostgreSQL server and has a password. The user runs it in DBeaver as `postgres`, and sets the password only there.

## Workflow

```
Every Monday at 8:00 ─┐
                      ├─ Read unfinished requests ─ Write emails ─ Send email ─(error)─ Mark run as failed
Run by hand ──────────┘
```

| Step | Node | What it does |
|---|---|---|
| Every Monday at 8:00 | Schedule Trigger | "If Execution Is Missed" is "Run the Most Recent Missed Execution" |
| Run by hand | Manual Trigger | the same workflow with one click |
| Read unfinished requests | Postgres, Execute Query | one row per freelancer, with the numbers and the list of requests |
| Write emails | Code | the subject and the HTML from that one row |
| Send email | Gmail | sends to the account email, without the n8n line at the end |
| Mark run as failed | Stop and Error | makes the run red under Executions |

The time zone `Europe/Sarajevo` is also set in the workflow itself, so it does not depend on the container.

### Query

```sql
SELECT u.name, u.email,
       count(*) FILTER (WHERE r.due_date < CURRENT_DATE)::int  AS overdue,
       count(*) FILTER (WHERE r.status = 'open')::int          AS open,
       count(*) FILTER (WHERE r.status = 'in_progress')::int   AS in_progress,
       json_agg(json_build_object(
         'part', CASE WHEN r.due_date < CURRENT_DATE      THEN 'overdue'
                      WHEN r.due_date <= CURRENT_DATE + 7 THEN 'week'
                      ELSE 'later' END,
         'title', r.title, 'client', c.name, 'project', p.name,
         'status', r.status, 'priority', r.priority,
         'due', to_char(r.due_date, 'FMDD Mon YYYY')
       ) ORDER BY r.due_date NULLS LAST, r.id)                 AS requests
FROM users u
JOIN clients c  ON c.user_id = u.id
JOIN projects p ON p.client_id = c.id
JOIN requests r ON r.project_id = p.id
WHERE r.status <> 'done' AND u.email NOT LIKE '%@example.com'
GROUP BY u.id
```

- Requests of two freelancers cannot mix: SQL groups them by the user's id, and each later step works on one row at a time.
- A freelancer without unfinished requests has no row, so there is no email.
- SQL writes the date as text, such as "12 Jan 2027", so no time zone can move it by a day.

### When a step fails

- **Reading:** 3 tries, 5 seconds apart. Then the run fails and nothing is sent.
- **Sending:** no retry, because n8n repeats the whole step, and a freelancer could get the same email twice. If one email fails, the others are still sent, and then "Mark run as failed" makes the run red.
- The user sees failed runs under Executions in n8n.

## Email

```
Subject: Your week in Dogovor: 3 overdue, 7 unfinished

Hi Lejla Demo,
3 overdue · 5 open · 2 in progress

Overdue
  Replace the old price list
  Harbor Dental Studio, Clinic website redesign
  Due 20 Dec 2026 · Open · Medium priority

Due in the next 7 days
  ...

Later or no due date
  ...
```

- Simple HTML with inline styles, readable on a phone. The heading "Overdue" is red and the titles are bold.
- A part without requests is left out.
- Dates, statuses and priorities use the same words as the app.
- Text from users is escaped, so it always shows as plain text.
- There is no description, note or tag, and no link to the app, because localhost does not open on a phone.

## Google sign-in

- The Google app has the audience Internal, so only accounts of the ibu.edu.ba organization can sign in. The sending account must be one of them.
- Google ends a sign-in after 7 days for External apps with the status Testing. [An Internal app has no publishing status](https://support.google.com/cloud/answer/15549945), so [this rule](https://developers.google.com/identity/protocols/oauth2) does not apply to it.
- By default, n8n asks for access to the whole mailbox. In the credential, "Custom Scopes" is on and allows only `https://www.googleapis.com/auth/gmail.send`. The workflow does not use the option "Sender Name", because it needs more access.
- The user tries the sign-in by hand before anything else is built.
- **Fallback:** if the university blocks the sign-in, the work stops and the user decides about SMTP. SMTP needs a personal Gmail account with 2-Step Verification, because [Google offers no app passwords for school accounts](https://support.google.com/accounts/answer/185833).

## Secrets

- The database password and the Google sign-in are only in the credentials of the local n8n.
- The export shows only the id and the name of a credential, so a name must not contain an email address.
- The export must not have pinned data, because that is a copy of real rows.

## Accepted limits

- The computer, Docker and PostgreSQL must be running. A missed run is sent late.
- The overdue rule exists twice, in `backend/app/services/requests.py` and in the workflow. A change must be made in both.
- Gmail accepts an address that does not exist and returns a message later, so such a run is not red.
- Changing the Google password ends the sign-in. The user then signs in again in n8n.

## Changes to other documents

The status in `roadmap.md` and the boxes of the Phase 5 `validation.md` change together with this spec. The other changes are made in task group 1, after the user approves this spec.

- **`roadmap.md`:** Phase 5 is done and Phase 6 is in progress. In Phase 6, the note about "open" gets the decision. Phase 9 gets the notes from "Recorded for later phases" below.
- **Phase 5 `validation.md`:** tick the last three boxes. Pull request #7 is merged and both jobs were green.
- **`tech-stack.md`:**
  - the planned folder `n8n/` becomes `automations/`, as the course lab says
  - "Automation (n8n)" gets the decisions above and a link to this spec
  - the two open decisions for Phase 6 are removed
- **`CLAUDE.md`:** the rule that every query goes through `services/ownership.py` gets one exception, the query of this workflow. The overdue rule has a note that it exists twice.

`README.md` and the other parts of `CLAUDE.md` change in the last task group. `mission.md` does not change.

## Recorded for later phases

**Phase 9:**

- The live database needs its own `n8n_reader`. The time zone of that database decides what is overdue.
- A new address for n8n needs a new redirect address in Google Cloud.
- The app does not verify email addresses. On the public URL, someone could register with another person's address, and that person would get the weekly email. This must be decided before n8n reads the live database.

## Context

- Two open decisions in `tech-stack.md` are due in this phase: how n8n runs and logs in, and what the email covers. Both are answered above. Where n8n runs for the live app stays open until Phase 9.
- The user made these decisions on 28 December 2026.
- The installed n8n is version 3.7.6. PostgreSQL already accepts connections from the container through `host.docker.internal`, so its configuration does not change.
- The PostgreSQL server uses the time zone `Europe/Warsaw`, which has the same clock as `Europe/Sarajevo`.
- The Phase 4 spec added filters for status and overdue to `GET /api/requests`. The workflow does not use them, because it reads the database directly.
- "Request" means a change request from a client, not an HTTP request.

## Open questions

None. The user's test email arrived, so ibu.edu.ba allows the Gmail sign-in, and the access `gmail.send` is enough for the Gmail node.
