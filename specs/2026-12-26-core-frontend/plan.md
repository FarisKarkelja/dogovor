# Phase 5 plan: Core frontend

Branch: `feature/phase-5-core-frontend`

There are ten task groups, done in this order, in one pull request: first the frame (2), then one record type at a time, then the final look (9). Tags come before requests, because the request form needs tags. Each group ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

The backend does not change. If a page needs something that the API does not have, the work stops and the user decides.

Groups 2 to 9 are finished only when these are true too:

- the build succeeds
- the new or changed pages were checked in the browser at 375 px and at a desktop width
- register, login and logout still work

## Existing code to reuse

| File in `frontend/src` | Use |
|---|---|
| `services/api.js` | stays the only way to the API. `call` and `callWithToken` are extended, not replaced. |
| `components/RequireLogin.jsx`, `stores/auth.js` | the login check and the 401 handling stay as they are |
| `components/Field.jsx`, `Button.jsx`, `StatusMessage.jsx` | extended for optional fields and other kinds of buttons |
| `pages/RegisterPage.jsx` | its pattern for messages next to fields, 422 answers and focus |
| `pages/StatusPage.jsx` | its pattern for loading, "Try again" and ignoring old answers becomes one shared hook |

## 1. Spec and decisions

1. Write this spec folder.
2. In `roadmap.md`, mark Phase 4 as done and Phase 5 as in progress. In the Phase 4 `validation.md`, tick the last three boxes.
3. After the user approves the spec, make the changes to `tech-stack.md` and `roadmap.md` that are listed in `requirements.md`.

**Finished when:** the user has approved the spec, and the other documents agree with it.

## 2. Layout and style

1. Set the accent colour in `index.css`, and use it for buttons and links on the existing pages.
2. Add the page frame for logged-in users: the bar at the top with "Log out", and the menu, at the bottom on a phone and at the top on a desktop.
3. Add the file with the icons.
4. Add the kinds of buttons that the pages need: main, secondary and delete.
5. Move the home page into the new frame, still with only the name and email.

The menu starts with Home. Each group below adds its own link, so no commit has a link to a page that does not exist.

**Finished when:** the frame works on a phone and a desktop, and login, register, status and logout behave as before.

## 3. Clients and the shared parts

1. In `services/api.js`, add update and delete with the token, accept an answer without a body, and add the calls for clients.
2. Add the shared parts:
   - the hook that loads data, with loading, error and "Try again"
   - the message for a record that does not exist
   - the line with the path at the top of a page
   - the delete dialog
   - optional fields
3. Add the client list, the client page and the forms to add and edit a client.

**Finished when:** a client can be added, read, edited and deleted, with every state from "Behaviour" in `requirements.md`.

## 4. Projects

1. Add the calls for projects.
2. Add the list of projects to the client page.
3. Add fields with several lines to the shared parts, for the description.
4. Add the project page with its description, and the forms to add and edit a project.

**Finished when:** a project can be added, read, edited and deleted, and the path line leads back to its client.

## 5. Tags

1. Add the calls for tags.
2. Add the Tags page, where a tag is added, renamed and deleted in place.

**Finished when:** all of this works, a used name shows the message from the API, and the dialog says that the requests stay.

## 6. Requests in a project

1. Add the calls for requests.
2. Add the function that shows a date.
3. Add the list of requests to the project page, with status, priority, due date, tags and the overdue label.
4. Add the request page with the three status buttons.
5. Add the forms to add and edit a request, with the tags.

**Finished when:** a request can be added, read, edited and deleted, one tap changes its status, and tags can be chosen, removed and created in the form.

## 7. All requests and home

1. Add the Requests page with its filters.
2. Change the home page to show what needs attention.

**Finished when:** every filter survives a refresh and the back button, and the numbers on the home page match the filtered lists that they open.

## 8. Notes

1. Add the calls for notes.
2. Add the function for today on the device, next to the one that shows a date.
3. Add the list of notes to the project page, below the requests or next to them on a wide screen.
4. Add the forms to add and edit a note.

**Finished when:** a note can be added, read, edited and deleted.

## 9. Final look

This replaces the style from group 2, as described under "Look" in `requirements.md`. Only the look changes.

1. Change this spec and the line about the look in `tech-stack.md`. The next steps start after the user approves them.
2. After the user agrees to the download, add the two Outfit files and their licence to `frontend/src/fonts/`.
3. In `index.css`, set the names of the colours, the font and the focus outline.
4. Change the shared parts, so that the pages change with them: cards, buttons, fields, labels, lists, the path line, messages, the delete dialog and both page frames.
5. Add one shared part for the dark green card at the top of the client, project and request page.
6. Give the home page its new layout.

**Finished when:** every page has the new look, components use only the names of the colours, and the checks under "Look" in `validation.md` pass.

## 10. Run instructions

1. Update `README.md`:
   - what works now and what is still planned
   - what opens after login in step 7
   - how to update an older copy: get the new code and start the app again. There is no new package, variable or migration.
2. Update `CLAUDE.md`:
   - the folders of the frontend and what belongs in each one
   - the shared parts that every new page uses: the loading hook, the delete dialog and the form fields
   - dates are handled only by the shared functions

`.github/workflows/tests.yml` needs no change.

**Finished when:** every new or changed step in `README.md` has been done and works.

## After the last group

Go through [validation.md](validation.md), then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
