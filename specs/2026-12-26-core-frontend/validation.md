# Phase 5 validation: Core frontend

Phase 5 can be merged when every box is checked. The decisions to compare with are in [requirements.md](requirements.md).

Claude checks with two invented accounts, `phase5.check@example.com` and `phase5.other@example.com`, both with the password `an invented test password`. Only the user logs in as a demo user, because only the user knows `DEMO_PASSWORD`.

## Automated checks

- [ ] All tests pass locally on `dogovor_test`. Their number is the same as in Phase 4, because the backend does not change.
- [ ] The frontend build succeeds.

## UI checks

Start the backend and the frontend, and create both accounts on the register page. Check every page at 375 px and at a desktop width. Nothing is cut off, the page does not scroll sideways, and the bar at the bottom never hides the last button.

**Menu and frame**

- [ ] The menu is at the bottom on a phone and at the top on a desktop, and shows which page is open.
- [ ] A screen reader gets only the word of each link, because the icons have `aria-hidden`.
- [ ] The path line, such as "Demo Bistro > Demo website", leads back to the client and the project.

**Look**

- [ ] Every page has the new colours, corners and font, also the letters č, ć, đ, š and ž. The font files come from the app's own address.
- [ ] Every label shows its word: Open, In progress, Done, High priority, Overdue and the tags.
- [ ] Text has a contrast of at least 4.5:1 on white, mint, yellow, the notes card and dark green. This includes quiet text, links, labels, buttons and error messages.
- [ ] With the Tab key, the focus outline is visible on white, mint, yellow and dark green.
- [ ] At 320 px nothing scrolls sideways, also with a name of 200 letters without a space.

**Every record type: client, project, request, note, tag**

- [ ] It can be added, read, edited and deleted, and each change is still there after a refresh.
- [ ] An empty required field and a text that is too long each show a message next to the field, and the typed values stay.
- [ ] Emptying an optional field removes its value.
- [ ] The save button is disabled while saving, and the back button does not return to the saved form.
- [ ] "Cancel" saves nothing and opens the page of the record when editing, or the page one level up when adding. For a note it is its project. This also works when the address of the form was opened directly in a new tab.

**Empty states**

- [ ] With no requests at all, Home explains the first steps (a client, then a project, then a request), and its link opens Clients.
- [ ] With requests but none overdue, and then with none due next, Home says so in that part, for example "Nothing is overdue", without a button to add a record.
- [ ] With no requests at all, the Requests page says that a request is added on a project's page.
- [ ] A filter without results shows its own message, such as "No overdue requests".
- [ ] Every other empty list says so and has a button to add the first record.

**Loading and errors**

- [ ] On a slow network, each page shows its loading state first.
- [ ] With the backend stopped, each page shows an error, and "Try again" works after the backend starts. A form keeps its typed values.
- [ ] A deleted record, an id that does not exist and `/clients/abc` show the same message, with a link back to the list.
- [ ] 404 while saving: open the form for a new request and fill it in, delete its project in another tab, then save. The form shows "Project not found.", and the typed values stay.

**Tags in the request form**

- [ ] Tags can be chosen and removed, and the saved request shows exactly the chosen ones.
- [ ] Enter in "New tag" adds the tag and chooses it, and the request is not saved.
- [ ] Open the form, create the tag "Urgent" in another tab, then type "urgent" in "New tag". The existing tag "Urgent" is chosen, and there is no second one.
- [ ] Type a name in "New tag" and press "Save" without adding it. The form is not saved, and a message next to the field asks to add the tag or to empty the field. After either one, the form saves.
- [ ] If the used name is not in the list from the API (its answer is changed in the browser for this check), the form shows "You already have a tag with this name."

**Dates and overdue**

- [ ] A half-typed due date shows a message next to the field, and the saved due date does not change. The same happens with only "20" as the year.
- [ ] With the browser's time zone set to New York and then to Tokyo, a saved date shows the same day in the list, on the page and in the form.
- [ ] With a time zone where the local date is not the UTC date, a new note starts with the local date.
- [ ] A due date of yesterday is overdue, with the red label. Its date is red on white and yellow on dark green. Today, tomorrow, no due date and a done request are not.
- [ ] The three status buttons save at once, and the overdue label changes with them. With the backend stopped, an error shows and the old status stays.

**Filters**

- [ ] Each button shows the right requests, the tag list works alone and together with a button, and a refresh and the back button keep the choice.
- [ ] `/requests?show=abc` and `/requests?tag=abc` show the list without a filter.
- [ ] The three numbers on Home match the lists that they open.

**Delete dialog**

- [ ] For each record type it names the record and says what else is deleted, as in `requirements.md`.
- [ ] For a tag it says that its requests stay. After the delete they are still there, without the tag.
- [ ] "Cancel" and Esc close it and delete nothing, and it works with only the keyboard.
- [ ] On a slow network, "Delete" is disabled while deleting.
- [ ] If the record was already deleted in another tab, the next page opens without an error.

**Your data only**

- [ ] The second account sees none of the first account's records in any list.
- [ ] The first account's addresses for a client, project, request and note show the second account the same message as an id that does not exist.

**Text from users**

- [ ] `<img src=x onerror=alert(1)>` as a client name, a request description and a note shows as plain text, and no window opens.
- [ ] A name of 200 letters without a space does not break the page, and line breaks in a note stay.

**Login as before**

- [ ] "Register and log in", "Session" and "Errors and status" from the [Phase 3 validation](../2026-12-24-authentication/validation.md) still work.
- [ ] After a refresh on a page such as `/projects/7`, the same page opens again.

## API checks

Before this step, add a client with only a name to the first account in the app. Then use one PowerShell window.

```powershell
$api = "http://localhost:8000/api"
$login = '{"email":"phase5.check@example.com","password":"an invented test password"}'
$token = ($login | curl.exe -s -H "Content-Type: application/json" -d "@-" "$api/auth/login" | ConvertFrom-Json).access_token
$me = "Authorization: Bearer $token"
curl.exe -s -w "\n%{http_code}\n" -H $me "$api/clients"
```

- [ ] 200, and the new client has `null` for `company`, `email` and `phone`.

Open that client in the app and set its id from the address. Then delete it in the app and run the last two commands:

```powershell
$client = 1   # replace 1 with the id
curl.exe -s -w "\n%{http_code}\n" -H $me "$api/clients/$client"
curl.exe -i "$api/health"
```

- [ ] 404 with `{"detail":"Client not found."}`.
- [ ] Health still returns 200 and `{"status":"ok","database":"ok"}`.

## Cleanup

The user runs this in DBeaver on `dogovor_dev`. It deletes only the two invented accounts:

```sql
DELETE FROM users WHERE email IN ('phase5.check@example.com', 'phase5.other@example.com');
```

- [ ] Both accounts are deleted.

## Checks by the user

Run the seed first, so that the dates are right. Then log in as `lejla.demo@example.com`, on a desktop and on a phone or at 375 px.

- [ ] Home shows 3 overdue, 5 open and 2 in progress, a list of the 3 overdue requests, and 3 requests that are due next.
- [ ] On the Requests page, the tag "Bug" shows 2 requests. "Overdue" together with the tag "SEO" shows the message for no results.
- [ ] A client, a project, a request, a note and a tag can be added, changed and deleted.
- [ ] As `marko.demo@example.com`, Home shows 1 overdue, 1 open and 1 in progress, and nothing from Lejla.
- [ ] The style looks right on every page.

## Structure

Run these in the project folder.

```powershell
git diff main --stat -- backend .github frontend/package.json frontend/package-lock.json frontend/.env.example
Get-ChildItem frontend\src -Recurse -Include *.js, *.jsx | Select-String -Pattern "innerHTML" -SimpleMatch
Get-ChildItem frontend\src -Recurse -Include *.js, *.jsx | Select-String -Pattern "fetch(" -SimpleMatch
Get-ChildItem frontend\src -Recurse -Include *.jsx, *.css | Select-String -Pattern "(slate|teal|red|green|amber)-\d", "googleapis", "gstatic"
```

- [ ] The first command prints nothing: no change in the backend, workflow, packages or variables.
- [ ] The second command prints nothing, also not for `dangerouslySetInnerHTML`.
- [ ] The third command finds only `services/api.js`.
- [ ] The fourth command prints nothing: no colour without a name of our own, and no link to Google.

## No secrets or real data

- [ ] `git ls-files` shows no `.env` file, only `.env.example` files.
- [ ] No real secret or demo password is in the code, the README or the specs.
- [ ] Every name is invented, and every new email address ends in `example.com`.

## Scope and documents

- [ ] Nothing from Phase 6 or later is included, and nothing from "Out of scope" in `requirements.md`.
- [ ] `tech-stack.md`, `roadmap.md`, `README.md` and `CLAUDE.md` have the planned changes.
- [ ] Every new or changed step in `README.md` has been done and works.
- [ ] There is one approved commit for each task group in `plan.md`.

## On the pull request

The user pushes the branch and creates the pull request.

- [ ] The backend test job is green.
- [ ] The frontend build job is green.

## Phase 5 is done when

- [ ] The pages for clients, projects, requests, notes and tags work through the API.
- [ ] They have loading and error states, and work on mobile and desktop.
- [ ] All tests pass.
- [ ] The pull request is merged.

After the merge, Phase 5 is marked ✅ in `roadmap.md` on the next branch, never directly on main.
