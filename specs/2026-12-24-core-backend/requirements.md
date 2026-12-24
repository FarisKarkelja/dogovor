# Phase 4 requirements: Core backend

## Goal

A freelancer can create, read, update and delete their own clients, projects, requests, notes and tags through the API, and see all their requests in one list. Tests prove that nobody can read or change another freelancer's data, and that bad input never causes a 500.

## In scope

- Endpoints to list, create, read, update and delete the five record types
- One read-only list of all own requests, with filters for status and overdue
- One shared ownership check, and shared rules for text, email addresses and ids
- The calculated overdue value, and the tags of a request
- A layered structure in `backend/app`, with `auth.py` split into the same layers
- CORS for update and delete
- Tests, `README.md` and `CLAUDE.md`

## Out of scope

- Pages and every other frontend change (Phase 5)
- The weekly email, the MCP server and the Ask page (Phases 6 to 8)
- Paging, text search, a choice of order, and filters by client, tag or priority
- Moving a record to another parent
- `PUT`, changing several records in one call, and creating tags by name inside a request
- An archive, undo or history of changes, and a confirmation before a delete in the API
- Counts, such as the number of projects of a client
- Changes to the tables, new packages and new environment variables

## API

| Record | List and create | Read, update and delete |
|---|---|---|
| Client | `/api/clients` | `/api/clients/{client_id}` |
| Project | `/api/clients/{client_id}/projects` | `/api/projects/{project_id}` |
| Request | `/api/projects/{project_id}/requests` | `/api/requests/{request_id}` |
| Note | `/api/projects/{project_id}/notes` | `/api/notes/{note_id}` |
| Tag | `/api/tags` | `/api/tags/{tag_id}` |

| Call | Success |
|---|---|
| `GET` a list | 200 with a JSON list of all records, `[]` if there are none |
| `POST` | 201 with the new record |
| `GET` one record | 200 with the record |
| `PATCH` | 200 with the changed record |
| `DELETE` | 204 without a body |

- One more endpoint, `GET /api/requests`, lists all requests of the freelancer. That makes 26 new endpoints, and all of them need a login.
- The parent of a new record is only in the address, and it cannot be changed later.

### Fields that can be sent

| Record | Field | When creating | null | Rules |
|---|---|---|---|---|
| Client | `name` | required | no | text, up to 200 |
| | `company` | optional | yes | text, up to 200 |
| | `email` | optional | yes | valid address, up to 254, saved in lowercase |
| | `phone` | optional | yes | text, up to 50 |
| Project | `name` | required | no | text, up to 200 |
| | `description` | optional | yes | text, up to 5,000 |
| Request | `title` | required | no | text, up to 200 |
| | `description` | required | no | text, up to 5,000 |
| | `status` | optional, `open` | no | `open`, `in_progress` or `done` |
| | `priority` | optional, `medium` | no | `low`, `medium` or `high` |
| | `due_date` | optional | yes | date, also in the past |
| | `tag_ids` | optional, no tags | no | list of own tags, at most 50 ids |
| Note | `content` | required | no | text, up to 5,000 |
| | `agreed_on` | optional, today | no | date, also earlier or in the future |
| Tag | `name` | required | no | text, up to 50, unique for one freelancer without looking at capital letters |

### Fields in the answers

| Record | Fields |
|---|---|
| Client | `id`, `name`, `company`, `email`, `phone`, `created_at` |
| Project | `id`, `client_id`, `name`, `description`, `created_at` |
| Request | `id`, `project_id`, `title`, `description`, `status`, `priority`, `due_date`, `overdue`, `tags`, `created_at` |
| Note | `id`, `project_id`, `content`, `agreed_on`, `created_at` |
| Tag | `id`, `name`, `created_at` |

- `tags` is a list of small objects with `id` and `name`, from A to Z.
- `user_id` and `updated_at` are never in an answer. No page needs `updated_at`, and it does not change when only the tags of a request change.
- In `GET /api/requests` each request has two more fields:

```json
"project": {"id": 7, "name": "Table booking"},
"client": {"id": 3, "name": "Nina Novak"}
```

### Updates

`PATCH` changes only the fields that are sent.

| Sent | Result |
|---|---|
| a missing field | stays as it is |
| `null` for an optional field | the field is emptied |
| `null` for any other field | 422 |
| `{}` | 200, and nothing changes |

### Lists

| List | Order |
|---|---|
| Clients, projects, tags | by name from A to Z, ignoring capital letters |
| Notes | newest `agreed_on` first, then the newest note |
| Requests, in one project and in all | not done first, then the earliest due date, requests without a due date after the others |

- Records that are equal in this order are sorted by `id`, so the order is always the same.
- There is no paging, because one freelancer has little data.
- Only `GET /api/requests` has filters. Both are optional and work together:
  - `?status=open`, which can be repeated: `?status=open&status=in_progress`
  - `?overdue=true` or `?overdue=false`

### Errors

| Situation | Code | `detail` |
|---|---|---|
| Missing or invalid login | 401 | `Not authenticated` |
| Record does not exist, or belongs to another freelancer | 404 | `Client not found.`, and the same with `Project`, `Request`, `Note` or `Tag` |
| Tag name already used by this freelancer | 409 | `You already have a tag with this name.` |
| Invalid data | 422 | a list with the field and message of each error |
| Body that cannot be read, such as invalid UTF-8 | 400 | `There was an error parsing the body` (from FastAPI) |

After an error, nothing of the call is saved.

## Rules

### Ownership

- One shared query in `services/ownership.py` finds only the records of one freelancer. Clients and tags are checked directly, projects through the client, and requests and notes through project and client.
- Everything uses it: lists, single records, the parent of a new record, and every tag in `tag_ids`.
- The freelancer always comes from `CurrentUser`, never from the address or the body.
- A missing record and another freelancer's record give exactly the same 404.

### Overdue

- `overdue` is true when the due date is before today and the status is not `done`. Due today is not overdue. Without a due date it is false.
- "Today" is `CURRENT_DATE` in PostgreSQL, like the default of `agreed_on` and the dates in the seed.
- It is one SQL expression in `services/requests.py`, used for the answer and for the filter. It is never stored.

### Tags of a request

- The sent `tag_ids` replaces all tags of the request. `[]` removes them all.
- The same id twice counts once.
- If one tag does not exist or belongs to another freelancer, the answer is 404 with `Tag not found.`, and nothing of the request is saved.
- The unique rule in the database decides about a used tag name, also for two calls at the same moment. Changing `bug` to `Bug` on the same tag works. Only this rule becomes 409, never another database error.

### Two calls at the same moment

- The shared query locks a record before it is changed or deleted, before something is created under it, and before a tag is linked. A second call waits until the first one is saved.
- If the record was deleted meanwhile, the answer is 404.
- Tags are locked in the order of their ids, so two calls cannot block each other.
- A link between a request and a tag that is already gone is not an error. If a tag is deleted while a `PATCH` removes it from a request, the `PATCH` gives 200. If a request is deleted while one of its tags is being deleted, the `DELETE` gives 204. So the service changes links and deletes a request with plain SQL statements, never through the loaded `tags` list, where SQLAlchemy raises an error for a missing link.
- The answer to a `POST` or `PATCH` is read before the commit. A record that is deleted right after it was saved therefore still gives 201 or 200.
- If two calls change the same field, the last one wins.

### Validation

No bad input may reach the database.

- **Text:** spaces and line breaks around it are removed. Then it must have at least one visible character, no NUL character, and at most the length in the table above. Blank text gives 422 for optional fields too, so an empty field is sent as `null`.
- **Visible character:** this is the rule that registration already has for the name. It is a little stricter than the CHECK in the database, so it works the same on Windows and Linux.
- **5,000 characters** is a limit only in the API, because these three columns have none.
- **Ids** are from 1 to 2147483647, in addresses and in `tag_ids`. Anything else gives 422.
- **Unknown fields** give 422, so a typing mistake in a `PATCH` is not silently ignored. The shared handler removes the unknown name from the answer, because a 422 never repeats the input. Register and login still ignore unknown fields.

### Deleting

A delete is permanent and removes everything under the record, as in the [Phase 2 spec](../2026-12-23-database-schema/requirements.md). The API does not ask for a confirmation. A second delete gives 404. Deleting a tag removes it from its requests, and the requests stay.

## Structure

```
backend/app/
  main.py, config.py, database.py, security.py, login_limit.py, models.py   (stay where they are)
  dependencies.py   CurrentUser
  routers/          auth, clients, projects, requests, notes, tags
  schemas/          fields, and the same six files
  services/         errors, ownership, and the same six files
```

| Layer | What it does | What it does not do |
|---|---|---|
| `routers/` | addresses, status codes, input and answer schemas | no rules and no queries |
| `schemas/` | input and answer models; the shared field rules are in `fields.py` | no database |
| `services/` | ownership, overdue, order, tags and saving | nothing about HTTP: no FastAPI and no status codes |

- A service gets the session, the freelancer and the checked input. So Phases 6 to 8 can use the same functions with the same rules.
- Services raise simple errors with a message. One shared handler in `main.py` turns them into an answer:

| Error | Code |
|---|---|
| not found | 404 |
| conflict | 409 |
| wrong email or password | 401 |
| too many login attempts | 429 |

- The 401 for a missing or bad token stays in `dependencies.py`, because it is about the `Authorization` header.
- There is no repository layer, and there are no base classes for services or schemas.
- `auth.py` is split into the same layers without changing how it works. The Phase 3 tests prove this. Only their imports and patch paths may change.

## CORS

**Methods:** `GET`, `POST`, `PATCH` and `DELETE`. `PUT` is still refused. The headers and addresses do not change.

## Accepted limits

- On a server that uses UTC, a new day starts 1 or 2 hours late for Bosnia. This affects `overdue` and the default `agreed_on`.
- The API does not limit the size of a whole body or the number of records.
- An unknown filter name in the address is ignored, as FastAPI does by default.
- When several calls change or delete connected records at the same moment, for example swapping two tag names, or deleting a tag and a client, PostgreSQL can stop one of them, which then gives a 500. Nothing of that call is saved, and trying again gives the usual answer.
- From A to Z follows the language of the database, so letters such as "č" can be in another place on another computer.
- FastAPI also accepts a few other forms of a value, such as `"7"` for an id or a date with the time 00:00.

## Changes to other documents

These are made in task group 1, after the user approves this spec.

- **`tech-stack.md`**, under "Backend":
  - the three layers, `dependencies.py`, and what each one does
  - 400 in the status codes, for a body that cannot be read, and a used tag name as an example for 409
  - updates use `PATCH`, where a missing field stays as it is
  - unknown fields give 422, and a 422 does not repeat their names
  - long texts have at most 5,000 characters, and lists have no paging
  - overdue uses the date of the database
  - a link to this spec
- **`roadmap.md`:** Phase 3 is done and Phase 4 is in progress. Under Phase 4, add the list of all own requests. Add each note from "Recorded for later phases" below to its phase.
- **Phase 3 `validation.md`:** tick the last three boxes. Pull request #4 is merged and both jobs were green.

`CLAUDE.md` changes in the task groups that change its content. `mission.md` does not change.

## Recorded for later phases

- **Phase 5:**
  - a form sends `null` for an empty optional field, not an empty text
  - an answer to a delete has no body, but `services/api.js` now expects JSON in every answer
  - `GET /api/requests` shows what is open and what is late in all projects
- **Phase 6:** `GET /api/requests` has filters for status and overdue. Whether "open" includes requests in progress is still an open decision.
- **Phase 7:** the MCP tools use the functions in `services/`, with the same schemas and the same ownership query.
- **Phase 8:** the search uses the shared ownership query. A request description and a note each have at most 5,000 characters.
- **Phase 9:** the time zone of the live database decides when a new day starts, for overdue and the default `agreed_on`.

## Context

- No open decision in `tech-stack.md` is due in this phase.
- Registration already has its fix for a name with only invisible characters, which gave a 500 before, and a test for it. Both were merged on their own branch before this phase. Phase 4 only moves the rule to the shared field rules and keeps that test.
- The Phase 2 spec decided the limits of the columns, what a delete removes, and that the backend checks the owner of a tag. The Phase 3 spec decided the shared login check and that CORS changes in this phase.
- The user asked for `GET /api/requests`, because the mission is to see what is open and what is late, and Phases 5 to 7 need this list.
- Checked on 24 December 2026 with the installed versions: an id above 2147483647 and a list of 70,000 ids both fail in PostgreSQL, so without limits they would give a 500.
- "Request" means a change request from a client, not an HTTP request.

## Open questions

None.
