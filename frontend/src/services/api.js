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
