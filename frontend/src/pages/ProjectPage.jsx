import { useParams } from 'react-router'

import { ButtonLink } from '../components/Button.jsx'
import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import RecordList, { RecordLink } from '../components/RecordList.jsx'
import RequestFacts from '../components/RequestFacts.jsx'
import useLoad from '../hooks/useLoad.js'
import { getProjectAndClient, listRequests } from '../services/api.js'

export default function ProjectPage() {
  const { id } = useParams()
  const { data, error, tryAgain } = useLoad(loadPage, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="project" />

  const { project, client, requests } = data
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
      <div className="mt-6">
        <RecordList
          title="Requests"
          emptyTitle="No requests yet"
          emptyText="Add the first request for this project."
          addWord="Add request"
          addTo={`/projects/${project.id}/requests/new`}
        >
          {requests.map((request) => (
            <RecordLink
              key={request.id}
              to={`/requests/${request.id}`}
              name={request.title}
              detail={<RequestFacts request={request} />}
            />
          ))}
        </RecordList>
      </div>
    </>
  )
}

async function loadPage(id) {
  const [parents, requests] = await Promise.all([getProjectAndClient(id), listRequests(id)])
  return { ...parents, requests }
}
