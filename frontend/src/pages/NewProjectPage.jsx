import { useParams } from 'react-router'

import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import ProjectForm from '../components/ProjectForm.jsx'
import useLoad from '../hooks/useLoad.js'
import { createProject, getClient } from '../services/api.js'

export default function NewProjectPage() {
  const { id } = useParams() // the id of the client
  const { data: client, error, tryAgain } = useLoad(getClient, id)

  if (!client) return <LoadState error={error} tryAgain={tryAgain} record="client" />

  return (
    <>
      <PathLine client={client} />
      <Card>
        <ProjectForm
          title="Add project"
          save={(values) => createProject(client.id, values)}
          cancelTo={`/clients/${client.id}`}
        />
      </Card>
    </>
  )
}
