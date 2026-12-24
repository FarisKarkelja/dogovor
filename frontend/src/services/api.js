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
  return post('/api/auth/register', { name, email, password })
}

// Returns the token. A 401 is only a wrong email or password, not an ended session.
export async function logIn(email, password) {
  const { access_token } = await post('/api/auth/login', { email, password })
  return access_token
}

// Returns the logged-in user, with id, name and email.
export function getMe() {
  return callWithToken('/api/auth/me')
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

function post(path, body) {
  return call(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

// Returns the JSON of a successful answer. Throws an error with a message for the user,
// and with the status code if the API answered. A 422 also has the names of the wrong fields.
async function call(path, options) {
  let response, answer
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, signal: AbortSignal.timeout(10000) })
    answer = await response.json()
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
