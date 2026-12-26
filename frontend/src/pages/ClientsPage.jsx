import { Link } from 'react-router'

import { ButtonLink } from '../components/Button.jsx'
import Card from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import useLoad from '../hooks/useLoad.js'
import { listClients } from '../services/api.js'

export default function ClientsPage() {
  const { data: clients, error, tryAgain } = useLoad(listClients)

  if (!clients) return <LoadState error={error} tryAgain={tryAgain} />

  if (clients.length === 0) {
    return (
      <Card>
        <h2 className="text-lg font-semibold">No clients yet</h2>
        <p className="mt-2 text-slate-600">Add the first client that you work with.</p>
        <ButtonLink to="/clients/new" className="mt-4 w-full sm:w-auto">
          Add client
        </ButtonLink>
      </Card>
    )
  }

  return (
    <>
      <div className="mb-4 flex items-center justify-between gap-4">
        <h2 className="text-lg font-semibold">Clients</h2>
        <ButtonLink to="/clients/new">Add client</ButtonLink>
      </div>
      <Card>
        <ul className="divide-y divide-slate-200">
          {clients.map((client) => (
            <li key={client.id}>
              <Link to={`/clients/${client.id}`} className="block py-3 wrap-anywhere">
                <span className="font-medium text-accent underline">{client.name}</span>
                {client.company && <span className="block text-slate-600">{client.company}</span>}
              </Link>
            </li>
          ))}
        </ul>
      </Card>
    </>
  )
}
