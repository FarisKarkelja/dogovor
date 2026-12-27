import { Link } from 'react-router'

import { ButtonLink } from '../components/Button.jsx'
import Card, { CardLink } from '../components/Card.jsx'
import LoadState from '../components/LoadState.jsx'
import RecordList from '../components/RecordList.jsx'
import RequestLink from '../components/RequestLink.jsx'
import useLoad from '../hooks/useLoad.js'
import { listAllRequests } from '../services/api.js'
import { useAuth } from '../stores/auth.js'
import { FILTERS } from '../utils/requests.js'

export default function HomePage() {
  const user = useAuth((state) => state.user)
  const { data: requests, error, tryAgain } = useLoad(listAllRequests)

  if (!requests) return <LoadState error={error} tryAgain={tryAgain} />

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-x-3 wrap-anywhere">
        <h2 className="font-semibold">Welcome, {user.name}</h2>
        <p className="text-quiet">{user.email}</p>
      </div>
      {requests.length === 0 ? <FirstSteps /> : <Attention requests={requests} />}
    </div>
  )
}

function FirstSteps() {
  return (
    <Card>
      <h2 className="text-section">Your first steps</h2>
      <ol className="mt-2 list-decimal space-y-1 pl-5 text-quiet">
        <li>Add a client.</li>
        <li>Open the client and add a project.</li>
        <li>Open the project and add a request.</li>
      </ol>
      <ButtonLink to="/clients" className="mt-4 w-full sm:w-auto">
        Go to clients
      </ButtonLink>
    </Card>
  )
}

// What needs attention. Everything here comes from the one list of all requests.
function Attention({ requests }) {
  const overdue = requests.filter((request) => request.overdue)
  const open = requests.filter((request) => request.status === 'open')
  const inProgress = requests.filter((request) => request.status === 'in_progress')

  // The API sorts the list by due date, so the first five are the next ones.
  const dueNext = requests
    .filter((request) => request.due_date && request.status !== 'done' && !request.overdue)
    .slice(0, 5)

  // Two columns only on a wide screen. A long word cannot make a grid column wider.
  return (
    <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-2">
      <OverdueCard requests={overdue} />
      <div>
        <ul className="mb-6 grid grid-cols-2 gap-4">
          <NumberLink show="open" number={open.length} />
          <NumberLink show="in_progress" number={inProgress.length} tone="yellow" />
        </ul>
        <RecordList
          title="Due next"
          emptyTitle="Nothing is due next"
          emptyText="Requests without a due date do not show here."
        >
          {dueNext.map((request) => (
            <RequestLink key={request.id} request={request} />
          ))}
        </RecordList>
      </div>
    </div>
  )
}

// The number of overdue requests, which opens the Requests page, and the list of all of them.
function OverdueCard({ requests }) {
  const words = requests.length === 1 ? 'request is overdue' : 'requests are overdue'
  return (
    <Card tone="main">
      <h2 className="text-section">
        <Link to="/requests?show=overdue" className="group flex items-center gap-4 rounded-xl">
          <span className="text-7xl font-bold text-yellow">{requests.length}</span>
          <span className="group-hover:underline group-focus-visible:underline">{words}</span>
        </Link>
      </h2>
      {requests.length === 0 ? (
        <>
          <h3 className="mt-4 font-bold">Nothing is overdue</h3>
          <p className="text-quiet-on-dark">No unfinished request is past its due date.</p>
        </>
      ) : (
        <ul className="mt-4 space-y-3">
          {requests.map((request) => (
            <RequestLink key={request.id} request={request} />
          ))}
        </ul>
      )}
    </Card>
  )
}

// A card with a number that opens the Requests page with the same filter.
function NumberLink({ show, number, tone }) {
  return (
    <li>
      <CardLink to={`/requests?show=${show}`} tone={tone}>
        <span className="block text-5xl font-bold">{number}</span>
        <span className="mt-1 block font-medium group-hover:underline group-focus-visible:underline">
          {FILTERS[show]}
        </span>
      </CardLink>
    </li>
  )
}
