import { useParams } from 'react-router'

import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import RequestForm from '../components/RequestForm.jsx'
import useLoad from '../hooks/useLoad.js'
import { createRequest, getProjectAndClient, listTags } from '../services/api.js'

export default function NewRequestPage() {
  const { id } = useParams() // the id of the project
  const { data, error, tryAgain } = useLoad(loadPage, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="project" />

  const { project, client, tags } = data
  return (
    <>
      <PathLine client={client} project={project} />
      <Card>
        <RequestForm
          title="Add request"
          tags={tags}
          save={(values) => createRequest(project.id, values)}
          cancelTo={`/projects/${project.id}`}
        />
      </Card>
    </>
  )
}

async function loadPage(id) {
  const [parents, tags] = await Promise.all([getProjectAndClient(id), listTags()])
  return { ...parents, tags }
}
