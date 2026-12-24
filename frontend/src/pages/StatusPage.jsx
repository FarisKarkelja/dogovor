import { useEffect, useState } from 'react'

import Button from '../components/Button.jsx'
import StatusMessage from '../components/StatusMessage.jsx'
import { getDatabaseStatus } from '../services/api.js'

const STATES = {
  loading: {
    title: 'Checking…',
    text: 'Checking the API and the database.',
    dot: 'bg-slate-400 animate-pulse',
  },
  working: {
    title: 'Everything is working',
    text: 'The API and the database are running.',
    dot: 'bg-green-600',
  },
  databaseUnavailable: {
    title: 'Database unavailable',
    text: 'The API is running, but the database does not answer.',
    dot: 'bg-amber-500',
    isError: true,
  },
  apiUnreachable: {
    title: 'API unreachable',
    text: 'The API does not answer. Check that the backend is running.',
    dot: 'bg-red-600',
    isError: true,
  },
}

export default function StatusPage() {
  const [state, setState] = useState('loading')
  const [attempt, setAttempt] = useState(1)

  useEffect(() => {
    let isCurrent = true // an answer to an older check is ignored

    getDatabaseStatus()
      .then((database) => (database === 'ok' ? 'working' : 'databaseUnavailable'))
      .catch(() => 'apiUnreachable')
      .then((result) => {
        if (isCurrent) setState(result)
      })

    return () => {
      isCurrent = false
    }
  }, [attempt])

  function tryAgain() {
    setState('loading')
    setAttempt(attempt + 1)
  }

  const { title, text, dot, isError } = STATES[state]

  return (
    <>
      <StatusMessage title={title} text={text} dot={dot} />
      {isError && <Button onClick={tryAgain}>Try again</Button>}
    </>
  )
}
