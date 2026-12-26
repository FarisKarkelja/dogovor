# Phase 5 requirements: Core frontend

## Goal

A freelancer can manage clients, projects, requests, notes and tags in the browser, on a phone and on a desktop, and sees after login what is late and what is due next. Every page works through the API and has loading and error states.

## In scope

- A menu and a page frame for logged-in users
- Pages to list, read, add, edit and delete the five record types
- A Requests page with filters, and a home page that shows what needs attention
- One dialog to confirm every delete
- One look for all pages, including login, register and status, with its own colours and font
- `services/api.js` for update and delete
- `README.md` and `CLAUDE.md`

## Out of scope

- Backend changes, new packages and new environment variables
- Text search, a choice of order, paging, a filter by client, and a list of all projects or notes
- A dark version, and a warning before leaving a form with unsaved text
- Automated frontend tests, which are optional in Phase 10
- The weekly email, the MCP server and the Ask page (Phases 6 to 8)

## Pages

| Address | Content | Loads |
|---|---|---|
| `/` | home, what needs attention | all requests |
| `/requests` | all own requests, with filters | all requests, tags |
| `/clients` | list with name and company | clients |
| `/clients/new` | form | |
| `/clients/:id` | details and the client's projects | client, its projects |
| `/clients/:id/edit` | form with delete | client |
| `/clients/:id/projects/new` | form | client |
| `/projects/:id` | description, requests and notes | project, client, its requests, its notes |
| `/projects/:id/edit` | form with delete | project, client |
| `/projects/:id/requests/new` | form | project, client, tags |
| `/projects/:id/notes/new` | form | project, client |
| `/requests/:id` | all fields and the status buttons | request, project, client |
| `/requests/:id/edit` | form with delete | request, project, client, tags |
| `/notes/:id/edit` | form with delete | note, project, client |
| `/tags` | list, add, rename and delete in place | tags |

- All of these need a login. The endpoints from Phase 4 are enough for every page.
- Under a client, each page has a line such as "Nina Novak > Table booking" at the top. Its parts are links. On the page of a project or request it is inside the dark green card, and on a form it is above the white card.
- `/login`, `/register`, `/status`, logout, ended sessions and unknown addresses work exactly as in the [Phase 3 spec](../2026-12-24-authentication/requirements.md). Only their look changes. A login still always opens `/`.

### Menu

- One menu with Home, Requests, Clients and Tags. On a phone it is a bar at the bottom that is always visible. On a desktop it is in the bar at the top.
- "Log out" is always at the top. On a desktop, the user's name is next to it.
- Each link has a word and a small icon. The icons are SVG drawings in one file of the project. They are hidden from screen readers, which read only the word.

### Home

- a small "Welcome" line with the name and email
- three numbers: overdue, open and in progress. Each one opens the Requests page with that filter. Next to the first one it says "requests are overdue", or "request is overdue" for one.
- all overdue requests
- due next: the first 5 requests that are not done and not overdue, by due date. Requests without a due date are not in this list.

"Open" and "in progress" are counted separately. What "open" means in the weekly email is still an open decision for Phase 6.

### Requests page

- One row of buttons: All, Overdue, Open, In progress and Done. One is active at a time.
- A dropdown list for one tag, which works together with the buttons.
- The choice is in the address, so a refresh and the back button keep it: `?show=overdue&tag=5`. `show` is `overdue`, `open`, `in_progress` or `done`.
- An unknown value in `show` or `tag` counts as no filter.
- Overdue and status use the filters of the API. The tag filter works in the browser on the loaded list, because the API has none.
- Each request shows its project and client.
- A request cannot be added here, only on a project's page.

### Project page

- The requests come first, then the notes. On a wide screen they are side by side.
- Each part has its own "Add" button.
- A note shows its date and its whole text, with an "Edit" link. It has no page of its own.

### Request page

- Three buttons, Open, In progress and Done, save the new status at once. They are disabled while saving.
- The page then shows the request from the API's answer, so "Overdue" is always right.
- After an error, the message shows and the old status stays.

## Behaviour

### Loading and errors

- A page loads everything it needs and then shows it. It has one loading state, and one error with "Try again".
- An answer that belongs to an earlier address or attempt is ignored.
- A deleted record, another freelancer's record and a wrong id such as `/clients/abc` show the same message, "This client does not exist or was deleted.", with a link back to the list.

### Empty states

| Where | What it shows |
|---|---|
| Home, no requests at all | the first steps: add a client, then a project, then a request, with a link to Clients |
| Home, there are requests but none is overdue, or none is due next | says so in that part, for example "Nothing is overdue", without a button to add a record |
| Requests page without a filter, no requests at all | that a request is added on a project's page |
| Requests page, a filter without results | its own message, such as "No overdue requests" |
| Every other list | that it is empty, with the button to add the first record, for example "No clients yet" and "Add client" |

### Forms

| Form | Required | Optional |
|---|---|---|
| Client | name | company, email, phone |
| Project | name | description |
| Request | title, description, status (Open), priority (Medium) | due date, tags |
| Note | text, date (today) | |
| Tag | name | |

The values in brackets are already filled in for a new record.

- The browser checks only for empty required fields, unfinished dates and a new tag that was not added. The API checks everything else.
- Each 422 becomes a message next to its field, in simple words. The first wrong field gets the focus.
- An empty optional field is sent as `null`, never as an empty text.
- A text that is too long gives a message. Nothing is cut silently.
- The save button is disabled while saving. After an error, the typed values stay.
- A 404 while saving, for example because the project was deleted meanwhile, shows the API's message in the form, and the typed values stay.
- "Cancel" saves nothing and opens a fixed page, without using the browser history: the page of the record when editing, or the page one level up when adding. For a note, it is always the page of its project.

### Tags in the request form

- All own tags show as small buttons. A tap chooses a tag or removes it.
- "New tag" with "Add" creates a tag at once and chooses it. The tag stays, even if the request is not saved.
- Enter in "New tag" adds the tag and does not save the request.
- If the name is already used (409), the form loads the tags again and chooses the existing one, without looking at capital letters. If it cannot be found, the API's message shows.
- If "New tag" still has text when the user saves, the form does not save. A message next to the field asks to add the tag or to empty the field.

### Dates

- They show like "12 Jan 2027", and never move by a day because of the time zone.
- A half-typed or invalid date gives a message next to the field. It is never saved as `null`.
- A year before 1000 counts as half-typed, because the browser reads a typed "20" as the year 0020.
- "Today" for a new note is the local date of the device, not the UTC date.
- Whether a request is overdue always comes from the API.

### Deleting

"Delete" is at the bottom of the edit page, away from "Save". On the Tags page it shows while a tag is being edited. It opens a dialog in the app that names the record:

| Record | What the dialog says | Opens afterwards |
|---|---|---|
| Client | all its projects, requests and notes are deleted permanently | `/clients` |
| Project | all its requests and notes are deleted permanently | its client |
| Request | it is deleted permanently | its project |
| Note | it is deleted permanently | its project |
| Tag | it is removed from its requests, and the requests stay | stays on `/tags` |

- The dialog is the browser's own `<dialog>` element. "Cancel" and Esc close it.
- While deleting, "Delete" and "Cancel" are disabled and Esc does nothing, because closing the dialog cannot stop the delete. If the browser closes the dialog anyway, the next page still opens after a success, and an error opens the dialog again.
- An error shows in the dialog.
- If the record was already gone (404), this counts as deleted.

### After saving

The page of the record opens. For a note, it is the page of its project. The back button does not return to the saved form.

## Look

Deep green and yellow, rounded, calm and modern. Task group 9 builds it and changes only the look: addresses, forms, filters, loading, errors and the focus work as before.

### Colours

Each colour has one name in `index.css`. Components use only the names.

| Name | Colour | Used for |
|---|---|---|
| `page` | `#e4f1ec` | the page behind the cards |
| `white` | `#ffffff` | cards, and text on dark green and on danger |
| `main` | `#0b4a3d` | dark green cards, main buttons, links, the active menu link |
| `main-light` | `#155a4b` | rows on a dark green card, and a main button under the mouse |
| `yellow` | `#ffd43b` | the number card "In progress"; on dark green: the path, the big number and overdue dates |
| `ink` | `#10302a` | text |
| `quiet` | `#47655e` | quiet text, and the borders of fields and white buttons |
| `quiet-on-dark` | `#cfe6de` | quiet text on dark green |
| `line` | `#dcebe5` | lines between the records of a list |
| `danger` | `#b3261e` | overdue, errors and delete |
| `note` | `#fff3bf` | the card with the notes |

A label always shows its word:

| Label | Name | Background | Text |
|---|---|---|---|
| Open | `open` | `#bfe5d8` | `ink` |
| In progress | `progress` | `#ffe58a` | `ink` |
| Done | `done` | `#c9d3d0` | `ink` |
| A tag | `tag` | `#edf4f1` | `ink` |
| High priority | | `ink` | `white` |
| Overdue | | `danger` | `white` |

- Low and medium priority are plain text. The due date of an overdue request is `danger` on white and `yellow` on dark green.
- Text has a contrast of at least 4.5:1. So `danger` is never text on dark green (1.6:1), and `quiet` is never text on yellow (4.48:1).
- The focus outline has a dark and a white ring, so one of them always shows on white, mint, yellow and dark green.
- The dots of the messages, also on `/status`, use the same names: `quiet` while loading, `main` when all works, `yellow` when the database is unavailable, and `danger` for an error. The text next to a dot says the same.

### Font and shape

- The font is Outfit, in two local woff2 files, latin and latin-ext, with its licence file. It is not a package and not a link to Google.
- Page titles are about 32 px and bold, and section titles about 22 px.
- Cards have no border and 24 px corners. Buttons and fields have 12 px corners.
- There are no animations, except simple hover colours. The dot of a loading message no longer blinks.

### Pages

- **Top bar:** the name "dogovor", then on a desktop the menu in a white rounded box with the active link white on `main`, then the user and "Log out". On a phone the menu stays at the bottom, and the active icon keeps its dark line and is filled with yellow.
- **Home on a desktop:** two columns below the "Welcome" line. On the left is one dark green card with the big yellow number and the overdue list on lighter green rows. On the right are two number cards, Open in white and In progress in yellow, and "Due next" below them.
- **Home on a phone:** all of this in one column, in the same order. Only the two number cards stay side by side.
- **Client, project and request:** a dark green card at the top with the path, the title, the details and "Edit". A client has no page above it, so its card has no path.
- **Request:** the status buttons are in a white card below the dark green one, because their error message cannot be read on dark green.
- **Notes:** a light yellow card, with lines in `yellow` between the notes.
- **Login, register and status:** a dark green part with the name "dogovor" and the sentence "A client log for freelance web developers". On a desktop it is a side next to the white form card, and on a phone it is above it.

### Links and text

- Links in lists are bold text without an underline until hover or focus. All other links keep the underline.
- A client's email and phone are links that open the mail or phone app.
- There is no "Saved" message, because the page with the new data shows it.
- Text from users is plain text with its line breaks, never HTML.
- Nothing scrolls sideways from 320 px on, also with very long names.

## Accepted limits

- A page shows the data from when it was opened. Changes in another tab show after a refresh.
- Saving a form sends all its fields, so it also replaces a change that was made in another tab meanwhile.
- If saving takes longer than 10 seconds, the app shows an error, although the record may be saved. Trying again can then create it twice.
- If the session ends while a form is open, the typed text is lost.
- The browser decides how its own date field looks.

## Changes to other documents

`roadmap.md` and the Phase 4 `validation.md` get their new status together with this spec. The other changes are made in task group 1, after the user approves this spec. The line about the look is changed again in task group 9.

- **`roadmap.md`:** Phase 4 is done and Phase 5 is in progress. Add the note from "Recorded for later phases" below to Phase 8.
- **Phase 4 `validation.md`:** tick the last three boxes. Pull request #6 is merged and both jobs were green.
- **`tech-stack.md`**, under "Frontend":
  - one menu, at the bottom on a phone and at the top on a desktop, with our own SVG icons
  - forms have their own page, and filters are in the address
  - every delete is confirmed in one shared dialog, the browser's own `<dialog>` element
  - the colours by name in `index.css`, a local font, and no dark version
  - a link to this spec

`CLAUDE.md` and `README.md` change in the last task group. `mission.md` does not change.

## Recorded for later phases

- **Phase 8:** a note has no page of its own, so a source on the Ask page links to the note's project. The menu has space for a fifth link.

## Context

- No open decision in `tech-stack.md` is due in this phase.
- The Phase 2 spec decided that the UI asks for confirmation before deleting a client or project, and says that everything under it is deleted permanently. This spec uses one dialog for all five types.
- The Phase 4 spec decided that an empty optional field is `null`, that a delete has no body in its answer, and that `GET /api/requests` shows what is open and late.
- The user chose the pages, the menu, the home page, the forms, the delete dialog, the filters, the tags, the overdue label and a first style on 26 December 2026. After task group 8, the user chose the final look, which replaces that style.
- `services/api.js` now expects JSON in every answer, so a delete would look like an error.
- "Request" means a change request from a client, not an HTTP request.

## Open questions

None.
