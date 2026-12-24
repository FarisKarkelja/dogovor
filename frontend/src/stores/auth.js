import { create } from 'zustand'

const KEY = 'dogovor-token'

// Only the token is saved in localStorage. The user always comes from the API.
export const useAuth = create(() => ({
  token: localStorage.getItem(KEY),
  user: null,
  notice: null, // a message for the login page
}))

const { getState, setState } = useAuth

export function saveLogin(token) {
  localStorage.setItem(KEY, token)
  setState({ token, user: null, notice: null })
}

export function logOut() {
  localStorage.removeItem(KEY)
  setState({ token: null, user: null, notice: null })
}

// Called when the API refuses a token. A late answer for an old token changes nothing.
export function endSession(token) {
  followSavedToken()
  if (getState().token !== token) return
  localStorage.removeItem(KEY)
  setState({ token: null, user: null, notice: 'Your session has ended. Log in again.' })
}

// The user is saved only while the token that loaded it is still the current one.
export function setUser(token, user) {
  if (getState().token === token) setState({ user })
}

export function clearNotice() {
  setState({ notice: null })
}

// Another tab can change the token. The old user is then removed with the old token.
function followSavedToken() {
  const token = localStorage.getItem(KEY)
  if (token !== getState().token) setState({ token, user: null, notice: null })
}

window.addEventListener('storage', followSavedToken)
// The back button can show a page from the browser's memory, which missed the storage event.
window.addEventListener('pageshow', followSavedToken)
