import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router'

import Button, { ButtonLink } from '../components/Button.jsx'
import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import RequestFacts from '../components/RequestFacts.jsx'
import useLoad from '../hooks/useLoad.js'
import { getRequestAndParents, updateRequest } from '../services/api.js'
import { STATUSES } from '../utils/requests.js'

export default function RequestPage() {
  const { id } = useParams()
  const { data, error, tryAgain } = useLoad(getRequestAndParents, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="request" />

  const { request, project, client } = data
  return (
    <>
      <PathLine client={client} project={project} />
      <RequestCard loadedRequest={request} />
    </>
  )
}

// After a new status, the card shows the request from the API's answer, so "Overdue" is right.
function RequestCard({ loadedRequest }) {
  const [request, setRequest] = useState(loadedRequest)

  return (
    <Card>
      <div className="flex items-start justify-between gap-4">
        <h2 className="text-lg font-semibold wrap-anywhere">{request.title}</h2>
        <ButtonLink kind="secondary" to={`/requests/${request.id}/edit`} className="shrink-0">
          Edit
        </ButtonLink>
      </div>
      <RequestFacts request={request} />
      <p className="mt-4 wrap-anywhere whitespace-pre-wrap">{request.description}</p>
      <StatusButtons request={request} onSaved={setRequest} />
    </Card>
  )
}

// One tap saves the new status, and sends nothing else.
function StatusButtons({ request, onSaved }) {
  const pressed = useRef(null)
  const [error, setError] = useState(null)
  const [isSaving, setIsSaving] = useState(false)

  // The pressed button loses the focus while it is disabled. It gets the focus back, but not if
  // the user is already somewhere else.
  useEffect(() => {
    if (!isSaving && document.activeElement === document.body) pressed.current?.focus()
  }, [isSaving])

  async function handleClick(button, status) {
    pressed.current = button
    setError(null)
    setIsSaving(true)
    try {
      onSaved(await updateRequest(request.id, { status }))
    } catch (error) {
      setError(error.message)
    }
    setIsSaving(false)
  }

  return (
    <div role="group" aria-labelledby="status-title" className="mt-6">
      <h3 id="status-title" className="font-medium">
        Status
      </h3>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {Object.entries(STATUSES).map(([status, word]) => (
          <Button
            key={status}
            kind={status === request.status ? 'main' : 'secondary'}
            className=""
            aria-pressed={status === request.status}
            disabled={isSaving}
            onClick={(event) => handleClick(event.currentTarget, status)}
          >
            {word}
          </Button>
        ))}
        {isSaving && <span className="text-slate-600">Saving…</span>}
      </div>
      {error && (
        <p role="alert" className="mt-2 text-red-700">
          {error}
        </p>
      )}
    </div>
  )
}
