import { useParams } from 'react-router'

import { ButtonLink } from '../components/Button.jsx'
import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import RecordList from '../components/RecordList.jsx'
import RequestLink from '../components/RequestLink.jsx'
import useLoad from '../hooks/useLoad.js'
import { getProjectAndClient, listNotes, listRequests } from '../services/api.js'
import { showDate } from '../utils/dates.js'

export default function ProjectPage() {
  const { id } = useParams()
  const { data, error, tryAgain } = useLoad(loadPage, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="project" />

  const { project, client, requests, notes } = data
  return (
    <>
      <PathLine client={client} />
      <Card>
        <div className="flex items-start justify-between gap-4">
          <h2 className="text-lg font-semibold wrap-anywhere">{project.name}</h2>
          <ButtonLink kind="secondary" to={`/projects/${project.id}/edit`} className="shrink-0">
            Edit
          </ButtonLink>
        </div>

        {/* An empty description is left out. pre-wrap keeps the line breaks of the text. */}
        {project.description && (
          <p className="mt-4 wrap-anywhere whitespace-pre-wrap">{project.description}</p>
        )}
      </Card>

      {/* Side by side only on a wide screen. A long word cannot make a grid column wider. */}
      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div>
          <RecordList
            title="Requests"
            emptyTitle="No requests yet"
            emptyText="Add the first request for this project."
            addWord="Add request"
            addTo={`/projects/${project.id}/requests/new`}
          >
            {requests.map((request) => (
              <RequestLink key={request.id} request={request} />
            ))}
          </RecordList>
        </div>
        <div>
          <RecordList
            title="Notes"
            emptyTitle="No notes yet"
            emptyText="Add the first note for this project."
            addWord="Add note"
            addTo={`/projects/${project.id}/notes/new`}
          >
            {notes.map((note) => (
              <NoteItem key={note.id} note={note} />
            ))}
          </RecordList>
        </div>
      </div>
    </>
  )
}

// All of these load at the same time. If one fails, the page shows that error.
async function loadPage(id) {
  const [parents, requests, notes] = await Promise.all([
    getProjectAndClient(id),
    listRequests(id),
    listNotes(id),
  ])
  return { ...parents, requests, notes }
}

// A note has no page of its own, so its whole text is here. Several notes can have the same date,
// so a screen reader also gets the start of the text with "Edit".
function NoteItem({ note }) {
  const { id, content, agreed_on } = note
  const date = showDate(agreed_on)
  const start = content.length > 50 ? `${content.slice(0, 50)}…` : content
  return (
    <li className="py-3">
      <div className="flex items-center justify-between gap-4">
        <span className="font-medium">{date}</span>
        <ButtonLink
          kind="secondary"
          to={`/notes/${id}/edit`}
          className="shrink-0"
          aria-label={`Edit note from ${date}: ${start}`}
        >
          Edit
        </ButtonLink>
      </div>
      <p className="mt-2 wrap-anywhere whitespace-pre-wrap">{content}</p>
    </li>
  )
}
