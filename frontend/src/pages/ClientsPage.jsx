import LoadState from '../components/LoadState.jsx'
import RecordList, { RecordLink } from '../components/RecordList.jsx'
import useLoad from '../hooks/useLoad.js'
import { listClients } from '../services/api.js'

export default function ClientsPage() {
  const { data: clients, error, tryAgain } = useLoad(listClients)

  if (!clients) return <LoadState error={error} tryAgain={tryAgain} />

  return (
    <RecordList
      title="Clients"
      isPage
      emptyTitle="No clients yet"
      emptyText="Add the first client that you work with."
      addWord="Add client"
      addTo="/clients/new"
    >
      {clients.map(({ id, name, company }) => (
        <RecordLink key={id} to={`/clients/${id}`} name={name} detail={company} />
      ))}
    </RecordList>
  )
}
