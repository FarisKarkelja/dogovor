import { endSession, useAuth } from '../stores/auth.js'

const API_URL = import.meta.env.VITE_API_URL

// Returns the database status, 'ok' or 'unavailable'.
// Throws if there is no usable answer from the API.
export async function getDatabaseStatus() {
  const response = await fetch(`${API_URL}/api/health`, { signal: AbortSignal.timeout(10000) })
  const { database } = await response.json()

  if (database !== 'ok' && database !== 'unavailable') {
    throw new Error('Unexpected answer from the API')
  }
  return database
}

export function register(name, email, password) {
  return call('/api/auth/register', withJson('POST', { name, email, password }))
}

// Returns the token. A 401 is only a wrong email or password, not an ended session.
export async function logIn(email, password) {
  const { access_token } = await call('/api/auth/login', withJson('POST', { email, password }))
  return access_token
}

// Returns the logged-in user, with id, name and email.
export function getMe() {
  return callWithToken('/api/auth/me')
}

// A client has id, name, company, email, phone and created_at. An empty optional field is null.
export function listClients() {
  return callWithToken('/api/clients')
}

export async function getClient(id) {
  return callWithToken(`/api/clients/${checkId(id)}`)
}

export function createClient(client) {
  return callWithToken('/api/clients', withJson('POST', client))
}

export async function updateClient(id, changes) {
  return callWithToken(`/api/clients/${checkId(id)}`, withJson('PATCH', changes))
}

export async function deleteClient(id) {
  return callWithToken(`/api/clients/${checkId(id)}`, { method: 'DELETE' })
}

// A project has id, client_id, name, description and created_at. An empty description is null.
export async function listProjects(clientId) {
  return callWithToken(`/api/clients/${checkId(clientId)}/projects`)
}

export async function getProject(id) {
  return callWithToken(`/api/projects/${checkId(id)}`)
}

// The pages of a project also show its client. It loads second, because the project has its id.
export async function getProjectAndClient(id) {
  const project = await getProject(id)
  return { project, client: await getClient(project.client_id) }
}

export async function createProject(clientId, project) {
  return callWithToken(`/api/clients/${checkId(clientId)}/projects`, withJson('POST', project))
}

export async function updateProject(id, changes) {
  return callWithToken(`/api/projects/${checkId(id)}`, withJson('PATCH', changes))
}

export async function deleteProject(id) {
  return callWithToken(`/api/projects/${checkId(id)}`, { method: 'DELETE' })
}

// A request is a change that a client asks for, not an HTTP request. It has id, project_id, title,
// description, status, priority, due_date, overdue, tags and created_at. An empty due date is null.
// To save tags, "tag_ids" has the ids of all tags that the request should have.
export async function listRequests(projectId) {
  return callWithToken(`/api/projects/${checkId(projectId)}/requests`)
}

// The requests of all projects. Each one also has its project and client, with id and name.
// "show" is "overdue" or a status. Without it, the list has all requests.
export function listAllRequests(show) {
  if (!show) return callWithToken('/api/requests')
  const filter = show === 'overdue' ? 'overdue=true' : `status=${show}`
  return callWithToken(`/api/requests?${filter}`)
}

export async function getRequest(id) {
  return callWithToken(`/api/requests/${checkId(id)}`)
}

// The pages of a request also show its project and client.
export async function getRequestAndParents(id) {
  const request = await getRequest(id)
  return { request, ...(await getProjectAndClient(request.project_id)) }
}

export async function createRequest(projectId, request) {
  return callWithToken(`/api/projects/${checkId(projectId)}/requests`, withJson('POST', request))
}

export async function updateRequest(id, changes) {
  return callWithToken(`/api/requests/${checkId(id)}`, withJson('PATCH', changes))
}

export async function deleteRequest(id) {
  return callWithToken(`/api/requests/${checkId(id)}`, { method: 'DELETE' })
}

// A note has id, project_id, content, agreed_on and created_at. The list has the newest date first.
export async function listNotes(projectId) {
  return callWithToken(`/api/projects/${checkId(projectId)}/notes`)
}

export async function getNote(id) {
  return callWithToken(`/api/notes/${checkId(id)}`)
}

// The page to edit a note also shows its project and client.
export async function getNoteAndParents(id) {
  const note = await getNote(id)
  return { note, ...(await getProjectAndClient(note.project_id)) }
}

export async function createNote(projectId, note) {
  return callWithToken(`/api/projects/${checkId(projectId)}/notes`, withJson('POST', note))
}

export async function updateNote(id, changes) {
  return callWithToken(`/api/notes/${checkId(id)}`, withJson('PATCH', changes))
}

export async function deleteNote(id) {
  return callWithToken(`/api/notes/${checkId(id)}`, { method: 'DELETE' })
}

// A tag has id, name and created_at. The list is sorted by name.
export function listTags() {
  return callWithToken('/api/tags')
}

export function createTag(tag) {
  return callWithToken('/api/tags', withJson('POST', tag))
}

export async function updateTag(id, changes) {
  return callWithToken(`/api/tags/${checkId(id)}`, withJson('PATCH', changes))
}

export async function deleteTag(id) {
  return callWithToken(`/api/tags/${checkId(id)}`, { method: 'DELETE' })
}

// The result has status, answer and records. Without an answer from Gemini, "answer" is null.
// A record has type, id, title, text, agreed_on, project and client. The title of a note and the
// date of a request are null. Gemini can be slow, so this call may take longer than the others.
export function askQuestion(question) {
  return callWithToken('/api/ask', { ...withJson('POST', { question }), timeLimit: 40000 })
}

// An id can come from the address, so it can be any text. Only a whole number goes into a path.
// Anything else is a record that does not exist, the same as a 404 from the API.
function checkId(id) {
  if (/^\d+$/.test(id)) return id
  const error = new Error('This record does not exist.')
  error.status = 404
  throw error
}

// Every call that needs a login goes through here, so a refused token is handled once.
async function callWithToken(path, options = {}) {
  const { token } = useAuth.getState()
  const headers = { ...options.headers, Authorization: `Bearer ${token}` }
  try {
    return await call(path, { ...options, headers })
  } catch (error) {
    if (error.status === 401) endSession(token)
    throw error
  }
}

// The options of a call that sends data.
function withJson(method, body) {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

// Returns the JSON of a successful answer, or null if it has no body, as after a delete.
// Throws an error with a message for the user, and with the status code if the API answered.
// A 422 also has the names of the wrong fields. "timeLimit" is in milliseconds.
async function call(path, { timeLimit = 10000, ...options }) {
  let response, answer
  try {
    const signal = AbortSignal.timeout(timeLimit)
    response = await fetch(`${API_URL}${path}`, { ...options, signal })
    answer = response.status === 204 ? null : await response.json()
  } catch {
    throw new Error('The API is not available. Try again in a moment.')
  }
  if (response.ok) return answer

  // The detail of a 422 is a list, so the page writes its own messages for that code.
  const { detail } = answer
  const error = new Error(typeof detail === 'string' ? detail : 'Some details are not valid.')
  error.status = response.status
  if (error.status === 422) error.fields = detail.map((item) => item.loc.at(-1))
  throw error
}
