import { useEffect, useState } from 'react'

import { getDatabaseStatus } from './services/api.js'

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

export default function App() {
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
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-6 px-4 py-8 text-slate-900">
      <header>
        <h1 className="text-3xl font-bold">Dogovor</h1>
        <p className="mt-1 text-slate-600">A client log for freelance web developers</p>
      </header>

      <section className="rounded-lg border border-slate-200 p-4 sm:p-6">
        <div role="status">
          <h2 className="flex items-center gap-3 text-lg font-semibold">
            <span className={`size-3 shrink-0 rounded-full ${dot}`} aria-hidden="true" />
            {title}
          </h2>
          <p className="mt-2 text-slate-600">{text}</p>
        </div>

        {isError && (
          <button
            type="button"
            onClick={tryAgain}
            className="mt-4 w-full cursor-pointer rounded-md bg-slate-900 px-4 py-3 font-medium text-white hover:bg-slate-700 sm:w-auto"
          >
            Try again
          </button>
        )}
      </section>
    </main>
  )
}
