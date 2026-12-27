import { useNavigate, useParams } from 'react-router'

import Card from '../components/Card.jsx'
import DeleteDialog from '../components/DeleteDialog.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import RequestForm from '../components/RequestForm.jsx'
import useLoad from '../hooks/useLoad.js'
import { deleteRequest, getRequestAndParents, listTags, updateRequest } from '../services/api.js'

export default function EditRequestPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data, error, tryAgain } = useLoad(loadPage, id)

  if (!data) return <LoadState error={error} tryAgain={tryAgain} record="request" />

  const { request, project, client, tags } = data
  return (
    <>
      <PathLine client={client} project={project} request={request} />
      <Card>
        <RequestForm
          title="Edit request"
          request={request}
          tags={tags}
          save={(values) => updateRequest(request.id, values)}
          cancelTo={`/requests/${request.id}`}
        />
      </Card>
      <DeleteDialog
        title={`Delete the request ${request.title}?`}
        warning="It is deleted permanently."
        remove={() => deleteRequest(request.id)}
        onDeleted={() => navigate(`/projects/${project.id}`, { replace: true })}
      />
    </>
  )
}

async function loadPage(id) {
  const [parents, tags] = await Promise.all([getRequestAndParents(id), listTags()])
  return { ...parents, tags }
}
