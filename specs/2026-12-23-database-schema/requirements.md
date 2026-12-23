# Phase 2 requirements: Database schema

## Goal

Alembic migrations create all seven tables, a seed script fills them with demo data, and tests prove every rule. Requests and tags are many-to-many.

## In scope

- Alembic, set up for the development and test databases
- SQLAlchemy models and migrations for `users`, `clients`, `projects`, `requests`, `notes`, `tags` and `request_tags`
- A seed script with demo data
- Tests for the migrations, the database rules, the delete behaviour and the seed
- The migrate and seed commands in `README.md` and `CLAUDE.md`

## Out of scope

- API endpoints and request validation
- Login, password hashing and the Argon2 package
- Overdue in application code. This phase only makes sure that it can be calculated and is not stored.
- Frontend changes
- Columns or tables that only a later phase needs

## Database design

### Relationships

```mermaid
erDiagram
    users ||--o{ clients : has
    users ||--o{ tags : owns
    clients ||--o{ projects : has
    projects ||--o{ requests : has
    projects ||--o{ notes : has
    requests ||--o{ request_tags : "is linked by"
    tags ||--o{ request_tags : "is linked by"

    users {
        integer id PK
        varchar name
        varchar email UK
        varchar password_hash
        timestamptz created_at
        timestamptz updated_at
    }
    clients {
        integer id PK
        integer user_id FK
        varchar name
        varchar company "optional"
        varchar email "optional"
        varchar phone "optional"
        timestamptz created_at
        timestamptz updated_at
    }
    projects {
        integer id PK
        integer client_id FK
        varchar name
        text description "optional"
        timestamptz created_at
        timestamptz updated_at
    }
    requests {
        integer id PK
        integer project_id FK
        varchar title
        text description
        varchar status
        varchar priority
        date due_date "optional"
        timestamptz created_at
        timestamptz updated_at
    }
    notes {
        integer id PK
        integer project_id FK
        text content
        date agreed_on
        timestamptz created_at
        timestamptz updated_at
    }
    tags {
        integer id PK
        integer user_id FK
        varchar name
        timestamptz created_at
        timestamptz updated_at
    }
    request_tags {
        integer request_id PK, FK
        integer tag_id PK, FK
    }
```

### Rules for all tables

- **Primary key:** `id INTEGER GENERATED ALWAYS AS IDENTITY`, except in `request_tags`.
- **Timestamps:** `created_at` and `updated_at`, both `TIMESTAMPTZ NOT NULL DEFAULT now()`, on every table except `request_tags`. SQLAlchemy sets `updated_at` on each update. A change typed by hand in SQL does not.
- **No blank text:** every free text column has a CHECK that it contains at least one visible character (`column ~ '\S'`). A missing optional value is NULL, never an empty string.
- **Emails are lowercase:** `CHECK (email = lower(email))`, for users and clients.
- **Allowed values** are text columns with a CHECK, not PostgreSQL enum types, so a later migration can change them easily.
- **Constraint and index names** follow one pattern, so that migrations can refer to them:

| Kind | Example |
|---|---|
| Primary key | `pk_users` |
| Foreign key | `fk_clients_user_id_users` |
| CHECK | `ck_users_email_lowercase` |
| Unique | `uq_users_email` |
| Index | `ix_clients_user_id` |

The tables below leave out `id`, `created_at` and `updated_at`, because they are the same everywhere.

### users

| Column | Type | Null | Rules |
|---|---|---|---|
| name | VARCHAR(100) | no | not blank |
| email | VARCHAR(254) | no | **unique**, lowercase, not blank |
| password_hash | VARCHAR(255) | no | not blank |

### clients

| Column | Type | Null | Rules |
|---|---|---|---|
| user_id | INTEGER | no | FK to users, ON DELETE CASCADE, indexed |
| name | VARCHAR(200) | no | not blank, duplicates allowed |
| company | VARCHAR(200) | yes | not blank |
| email | VARCHAR(254) | yes | lowercase, not blank, not unique |
| phone | VARCHAR(50) | yes | not blank |

### projects

| Column | Type | Null | Rules |
|---|---|---|---|
| client_id | INTEGER | no | FK to clients, ON DELETE CASCADE, indexed |
| name | VARCHAR(200) | no | not blank, duplicates allowed |
| description | TEXT | yes | not blank |

### requests

| Column | Type | Null | Rules |
|---|---|---|---|
| project_id | INTEGER | no | FK to projects, ON DELETE CASCADE, indexed |
| title | VARCHAR(200) | no | not blank |
| description | TEXT | no | not blank |
| status | VARCHAR(20) | no | default `open`; only `open`, `in_progress`, `done` |
| priority | VARCHAR(20) | no | default `medium`; only `low`, `medium`, `high` |
| due_date | DATE | yes | a past date is allowed |

There is no overdue column or status. Overdue is always calculated from `due_date` and `status`.

### notes

| Column | Type | Null | Rules |
|---|---|---|---|
| project_id | INTEGER | no | FK to projects, ON DELETE CASCADE, indexed |
| content | TEXT | no | not blank |
| agreed_on | DATE | no | default `CURRENT_DATE`; an earlier or future date is allowed |

`agreed_on` is the day the agreement was made. It can be earlier than `created_at`, which is when the note was saved.

### tags

| Column | Type | Null | Rules |
|---|---|---|---|
| user_id | INTEGER | no | FK to users, ON DELETE CASCADE |
| name | VARCHAR(50) | no | not blank, saved as typed |

A unique index on `(user_id, lower(name))` means that "Bug" and "bug" cannot both exist for one freelancer. Two freelancers can each have "Bug".

### request_tags

| Column | Type | Null | Rules |
|---|---|---|---|
| request_id | INTEGER | no | FK to requests, ON DELETE CASCADE |
| tag_id | INTEGER | no | FK to tags, ON DELETE CASCADE, indexed |

The primary key is `(request_id, tag_id)`, so the same tag cannot be added twice to one request.

### Indexes

PostgreSQL does not index foreign keys by itself, so each one gets an index, unless another index already starts with that column.

| Index | Why |
|---|---|
| 7 primary keys | created automatically |
| `uq_users_email` | unique login email |
| `uq_tags_user_id_lower_name` | unique tag per freelancer; also covers `tags.user_id` |
| `ix_clients_user_id` | foreign key |
| `ix_projects_client_id` | foreign key |
| `ix_requests_project_id` | foreign key |
| `ix_notes_project_id` | foreign key |
| `ix_request_tags_tag_id` | foreign key |

There is no index on status or due date, because the data is small.

### What a delete removes

| You delete | Also deleted | Not touched |
|---|---|---|
| a user | everything they own | other freelancers' records |
| a client | its projects, their requests and notes, and those requests' tag links | tags |
| a project | its requests and notes, and those requests' tag links | client, tags |
| a request | its tag links | tags |
| a tag | its links | requests |
| a note | nothing | everything else |

Deletes are permanent. There is no archive or undo.

### What the database does not check

- It does not stop a link between one freelancer's request and another freelancer's tag. The backend checks this from Phase 4.
- It does not refuse a future `agreed_on`.

## Demo data

- `backend/seed.py` is run with one command and writes to the database in `DATABASE_URL`.
- It deletes only the demo users, found by their exact email addresses, with everything under them. Then it creates them again. Other accounts are not touched.
- It runs in one transaction, so if something fails, nothing changes.

| | users | clients | projects | requests | notes | tags | request_tags |
|---|---|---|---|---|---|---|---|
| `lejla.demo@example.com` | 1 | 3 | 4 | 8 | 6 | 5 | 10 |
| `marko.demo@example.com` | 1 | 1 | 1 | 3 | 2 | 2 | 2 |
| **Total** | **2** | **4** | **5** | **11** | **8** | **7** | **12** |

- The data covers every status and priority, requests without a due date, and a done request with a past due date.
- Due dates are relative to the day the seed runs. On that day, the first user has 3 overdue requests and the second has 1.
- The 8 notes have 8 different `agreed_on` dates, also relative to the day the seed runs and never in the future.
- 3 requests have more than one tag, and 5 tags are on more than one request.
- Both users have the tags "Bug" and "Design".
- One note is about a restaurant menu, as in the example in `mission.md`.
- Everything is invented and in English, and every email address ends in `example.com`.
- `password_hash` holds a placeholder text that is not a valid hash, so nobody can log in as a demo user in this phase.

## Packages

Alembic is the only new package. It is already in `tech-stack.md`, and `requirements.txt` gets its exact version, like the others.

## Changes to other documents

These are made in task group 1, after the user approves this spec.

- **`tech-stack.md`:** remove the Phase 2 row from "Open decisions", and add these rules under "Database":
  - Primary keys are integers created by PostgreSQL.
  - Deleting a record deletes everything under it, with `ON DELETE CASCADE`.
  - CHECK constraints refuse blank text, uppercase emails and unknown status or priority values. PostgreSQL enum types are not used.
  - The full design is in this spec.
- **`roadmap.md`:** add each note from "Recorded for later phases" below to its phase, so that later specs find it.
- **`mission.md`:** change the note line to: "A **note** has free text that records what was agreed with the client, and the date of the agreement."

## Recorded for later phases

The user decided these while this spec was written. Nothing else from later phases is planned here.

- **Phase 3:** registration also asks for a name. The seed creates a real Argon2 hash from a demo password in an environment variable. The password is never written in the code, the README or Git. If the variable is missing, the seed stops with a clear message.
- **Phase 4:** the backend checks that a request and its tags belong to the same freelancer, with a test.
- **Phase 5:** before deleting a client or project, the UI asks for confirmation and says that everything under it is deleted permanently.

## Context

- This spec settles the Phase 2 open decision in `tech-stack.md`: exact columns, types, keys and constraints, the priority values, and what happens to related records on delete.
- `mission.md` calls only the due date of a request optional, so the description is required.
- `mission.md` and `CLAUDE.md` did not say who owns a tag. Each freelancer has their own tags, because of the principle "Your data only".
- Phase 1 created no tables, so the first migration starts from an empty database.
- No new environment variable is needed.
- This phase has no endpoints, so the tests for a missing login and for another freelancer's data start with the phases that add them.

## Open questions

None.
