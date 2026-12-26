import { useNavigate, useParams } from 'react-router'

import Card from '../components/Card.jsx'
import ClientForm from '../components/ClientForm.jsx'
import DeleteDialog from '../components/DeleteDialog.jsx'
import LoadState from '../components/LoadState.jsx'
import PathLine from '../components/PathLine.jsx'
import useLoad from '../hooks/useLoad.js'
import { deleteClient, getClient, updateClient } from '../services/api.js'

export default function EditClientPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data: client, error, tryAgain } = useLoad(getClient, id)

  if (!client) return <LoadState error={error} tryAgain={tryAgain} record="client" />

  return (
    <>
      <PathLine client={client} />
      <Card>
        <ClientForm
          title="Edit client"
          client={client}
          save={(values) => updateClient(client.id, values)}
          cancelTo={`/clients/${client.id}`}
        />
      </Card>
      <DeleteDialog
        title={`Delete the client ${client.name}?`}
        warning="All projects, requests and notes of this client are deleted permanently too."
        remove={() => deleteClient(client.id)}
        onDeleted={() => navigate('/clients', { replace: true })}
      />
    </>
  )
}
