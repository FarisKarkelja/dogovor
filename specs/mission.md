# Mission

Dogovor (Bosnian for "agreement") is a client log for freelance web developers. It keeps clients, projects, change requests and notes in one place, so a freelancer can always find what was agreed and what still has to be done.

## The problem

Clients ask for changes in chats, emails and calls. Weeks later it is hard to say what was agreed, what is still open and what is late.

## Who it is for

- **Target user:** a freelance web developer who works with several clients at once. The author is one, so the need is real.
- **Project context:** Dogovor is a university course project. It must meet every course requirement and be easy to demo.

## What it does

A freelancer registers, logs in, and creates, reads, updates and deletes their own records:

- Each freelancer has **clients**, each client has **projects**, and each project has **change requests** and **notes**.
- A **change request** has a title, description, status, priority and an optional due date.
- A **note** has free text that records what was agreed with the client, and the date of the agreement.
- A request can have several **tags**, and a tag can be reused on many requests.

Request statuses are **open** (the default), **in progress** and **done**.

**Overdue is not a status.** It is calculated: the due date is in the past and the status is not done.

Three features build on these records later:

- **Weekly email:** an n8n workflow sends a summary of open and overdue requests.
- **MCP server:** an AI agent can list, create and update requests, and search notes.
- **Ask page:** answers questions such as "What did we agree with this client about the menu?" from the user's own notes and request descriptions.

## Principles

1. **Your data only.** A freelancer can never see or change another freelancer's data, in the app, through the MCP server or on the Ask page.
2. **Answers show their sources.** The Ask page lists the records behind each answer, and says so when it finds nothing relevant.
3. **Simple before clever.** Choose the simplest solution that meets the requirement. Do not over-engineer.
4. **Clean and functional.** The interface is in English, designed for mobile first, and always shows loading and error states.
5. **Demo data only.** Never enter real client data.

## Out of scope

- Client logins: clients are only records
- Email verification and password reset
- Teams or shared accounts
- Payments and invoices
- A translated interface

Registration is open so that the app can be tested.

## Success

- Every phase in [roadmap.md](roadmap.md) meets its "done when".
- The complete demo works on the public URL: register, log in, manage records, receive the weekly email, use the MCP tools and ask a question.
- The app is working, tested and deployed by 10 January 2027.
