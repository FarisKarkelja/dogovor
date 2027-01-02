# Phase 8 plan: RAG, the Ask page

Branch: `feature/phase-8-rag`

The task groups are done in this order, in one pull request. Each one ends in one commit, made only after the user approves it and its message. Decisions and reasons are in [requirements.md](requirements.md).

Every group with code is finished only when all tests pass, including those from earlier phases. If something is needed that is not in the spec, the work stops and the user decides.

## Who does what

| Claude | The user |
|---|---|
| writes the code and the tests, and runs all tests on `dogovor_test` | creates the Gemini key and puts it in `backend/.env` |
| runs the real checks of groups 4 and 8, after the user agrees | looks at the usage page in Google AI Studio and says how many requests were counted |
| checks the page with Playwright | logs in by hand in that browser window |
| checks the files for secrets | runs the migration on the development database, and the search for the key |

Claude never asks for the key and never prints it. The user only says whether a step worked.

## 1. Close Phase 7

1. In `roadmap.md`, mark Phase 7 as done.
2. In the Phase 7 `validation.md`, tick the last three boxes.

**Finished when:** the user has approved the commit.

## 2. Spec and decisions

1. Write this spec folder, and mark Phase 8 as in progress in `roadmap.md`.
2. After the user approves the spec, make the changes to `tech-stack.md` and `roadmap.md` that are listed in `requirements.md`.

**Finished when:** the user has approved the spec, and the other documents agree with it.

## 3. Word search

This part works without Gemini, so it comes first.

1. Add `services/search.py`: the own notes and requests of a user, each with its project, client and word score.
2. Add tests:
   - a word form, such as "pays" and "pay", and capital and small letters, also `č` and `Č`
   - one matching word is enough, and more matching words come first
   - a word only in the title, or in the name of the project, client or company
   - a question with only common words, or only symbols, finds nothing
   - `&`, `|`, `!`, `'`, `:` and `\` are normal characters
   - only own records, also if another freelancer's record matches better

## 4. Gemini settings and the embeddings call

1. Add the three settings, `.env.example` and `gemini.py` with the call for embeddings. Move `httpx2` to "App" in `requirements.txt`.
2. In `conftest.py`, set an empty key, and make every unexpected call to Gemini fail the test.
3. Add tests:
   - the exact address, header and body, and one vector for each text in the same order
   - the app starts without the three settings, and another model name is used
   - each of these gives `GeminiUnavailable`: no key, no connection, too slow, the codes 400, 401, 403, 429, 500 and 503, an answer that is not JSON, and a wrong number or size of vectors
   - a failed call is not repeated. Group 11 changes this for 503.
   - the key is never in a log, an error or the printed settings, also if the key has a line break
4. **Real check:** the user puts the key in `backend/.env`. Then Claude runs a small script outside the repo, with invented texts, that prints only numbers:
   - 5 short texts in one call give 5 vectors with 768 numbers
   - 4 texts with 5,000 characters fit in one call
   - the user looks at the usage page, to see if a batch counts as one request or as one for each text
5. Write the results in `requirements.md`. Our own result about the batch replaces the developer's report and its link.

If a result is different from the spec, the work stops and the user decides.

## 5. Table for embeddings

1. Add the model `Embedding` and migration 0003 with its downgrade.
2. Add tests:
   - exactly one of `note_id` and `request_id` is set, and each is unique
   - deleting the note, request, project, client or user deletes the embedding
   - 768 numbers are the same after saving and reading, within the precision of `REAL`
   - the migration goes up, down and up again
3. `test_seed.py` counts the rows of every table, so add the new one there.
4. The user runs the migration on the development database.

## 6. Keep the embeddings up to date

1. Add `services/embeddings.py`: the fingerprint, choosing what is missing, and saving.
2. Add tests:
   - a new record and a changed text are sent, and an unchanged one is not
   - a renamed client, project or company, a new title and another model make an embedding outdated
   - a new status, priority, due date or tag does not
   - at most 50 records and 60,000 characters, the last changed first, and the next question sends the rest
   - a record that is deleted while the app waits for Gemini is skipped, and the others are saved
   - two questions at the same moment leave one embedding for each record
   - nothing is saved if the call fails
   - no transaction is open during the call

## 7. Search by meaning and merging

1. Add the order by meaning, Reciprocal Rank Fusion and the best 5 to `services/search.py`.
2. Add tests:
   - the order by cosine similarity, with small vectors that can be checked by hand
   - a record that is good in both lists wins over one that is first in one list
   - only the best 20 of each list count
   - equal scores always give the same order
   - fewer than 5 records, and no match by words
   - an outdated embedding is not used, but the record is still found by words

## 8. Answer from the model

1. Add the answer call to `gemini.py`, with the rules from `requirements.md`.
2. Add tests:
   - the exact address, header and body, with `store: false`, the numbered records and today's date
   - `found` true and false
   - a blank answer, text that is not JSON, a missing field, and every failure from group 4 give `GeminiUnavailable`
   - a missing or wrong `used` counts as an empty list
   - a note with an instruction changes only the data, and the system instruction stays the same
3. **Real check:** after the user agrees, three questions on the demo data of Lejla. The answers and the numbers must fit the records.

## 9. `POST /api/ask` with fallback

1. Add `services/ask.py`, `schemas/ask.py` and `routers/ask.py`, and the route in `main.py`.
2. Add the route to `ROUTES` in `test_ownership.py`. Leave it out of `CREATES` there, because it creates no record.
3. Add tests for the sources:
   - one used record: only this one shows, with its data from the database
   - a number that does not exist, such as 0, 6, or 4 when only 3 records were sent, is ignored
   - duplicates: the record shows once
   - no number, or only wrong ones: the answer with all sent records, as `answered_without_sources`
   - a title or text that the model invents is never in a record
   - several used records keep the order of the search
4. Add tests for the steps:
   - every `status` except `limit_reached`, with exactly the fields of the answer, for a note and for a request
   - the embeddings call fails: the best 5 by words, and the model is not called
   - the answer call fails: the 5 records that were already found
   - no key: the word search, and no call
   - a user without records: `not_found`, and no call
   - a blank, missing or too long question and an unknown field give 422, without repeating the input
   - a note and a request can be added and changed while Gemini fails
5. Add tests for ownership: the records of another freelancer match better by words and by meaning. They are not in the answer, not in what is sent to Gemini, and get no embedding.

## 10. Limit of 50 questions

1. Add `question_limit.py`, and the status `limit_reached`.
2. Add tests:
   - 50 questions are answered, and the 51st gets the word search without a call to Gemini
   - there is room again when the oldest question is 24 hours old, and refused questions do not count
   - another user is not affected
   - a failed call counts, and a question without a call does not
   - many questions at the same moment never pass the limit
   - old counts are removed from the memory

## 11. One more try after 503

Added on 2 January 2027, after the first real question got 503. The reason is in `requirements.md`, under "Why one more try after 503".

1. Change `requirements.md`, this plan and `tech-stack.md`. The code starts after the user approves them.
2. In `call_gemini`, make the same call once more, 1 second after a 503. So it works for both calls.
3. In `conftest.py`, replace the wait for all tests, so no test waits for a real second.
4. Add or change tests, each for both calls:
   - 503 and then a good answer: the result is normal, the second call is exactly the same as the first, and the wait between them was 1 second
   - 503 twice gives `GeminiUnavailable`, with two calls and never a third
   - 503 and then another problem gives `GeminiUnavailable`, also with two calls
   - every other failure from groups 4 and 8 still makes only one call and never waits
   - the log has one line for each failed try, without the key or a text
5. Add a test that a question with a second try in both calls counts once toward the 50.
6. Some older tests use one 503 only as an example of a failed call. They use 500 instead.

## 12. Ask page

1. Add the call to `services/api.js`, with a time limit of 40 seconds.
2. Add `AskPage.jsx`, its address and the menu link with an icon.
3. Check it with Playwright at 320 px, 375 px and a desktop width. The user logs in by hand. For a state that is hard to reach, such as `limit_reached`, the answer of the API is changed in the browser.

**Finished when:** the UI checks in `validation.md` pass, and the frontend builds.

## 13. Run instructions in `README.md`

`README.md` and `CLAUDE.md` were one group at first, and got one commit each.

1. Update `README.md`:
   - what works now and what is still planned
   - a new step 12, "Turn on the Ask page": create a key in a Google project without billing, put it in `backend/.env`, and what to ask. Without this step, the page shows only matching records.
   - "Update an older copy", because there is a new migration
   - the number of migrations in step 5, the number of tests, and new rows under "If something goes wrong"

`.github/workflows/tests.yml` needs no change.

**Finished when:** every new or changed step in `README.md` has been done and works.

## 14. Rules in `CLAUDE.md`

1. Update `CLAUDE.md`:
   - the new files, and that only `gemini.py` calls Google
   - the key is never logged or printed, and tests never call Gemini
   - a change of the embedded text or the vector size makes every embedding outdated
   - the model only chooses sources by number

**Finished when:** the file names, functions and commands in `CLAUDE.md` match the real project.

## After the last group

Go through [validation.md](validation.md). Its results get their own approved commit, as in Phase 7. Then stop, list the commits and tell the user how to test. The user pushes the branch, creates the pull request and merges it.
