import { useEffect, useState } from 'react'
import { Navigate, Outlet } from 'react-router'

import { getMe } from '../services/api.js'
import { setUser, useAuth } from '../stores/auth.js'
import AppLayout from './AppLayout.jsx'
import Button from './Button.jsx'
import Card from './Card.jsx'
import StatusMessage from './StatusMessage.jsx'

// Shows the page only when the API has accepted the token and returned its user.
export default function RequireLogin() {
  const token = useAuth((state) => state.token)
  const user = useAuth((state) => state.user)

  if (!token) return <Navigate to="/login" replace />
  return (
    <AppLayout>
      {/* The key starts again for a new token. */}
      {user ? <Outlet /> : <LoadUser key={token} token={token} />}
    </AppLayout>
  )
}

function LoadUser({ token }) {
  const [error, setError] = useState(null)
  const [attempt, setAttempt] = useState(1)

  useEffect(() => {
    let isCurrent = true // an error from an older attempt is ignored

    getMe()
      .then((user) => setUser(token, user))
      .catch((error) => {
        if (isCurrent) setError(error.message)
      })

    return () => {
      isCurrent = false
    }
  }, [token, attempt])

  function tryAgain() {
    setError(null)
    setAttempt(attempt + 1)
  }

  const message = error
    ? { title: 'Your account could not be loaded', text: error, dot: 'bg-red-600' }
    : { title: 'Loading…', text: 'Checking your login.', dot: 'bg-slate-400 animate-pulse' }

  return (
    <Card>
      <StatusMessage {...message} />
      {error && <Button onClick={tryAgain}>Try again</Button>}
    </Card>
  )
}
