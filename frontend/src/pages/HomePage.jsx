import { Link } from 'react-router'

import { ButtonLink } from '../components/Button.jsx'
import Card from '../components/Card.jsx'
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
      <Card>
        <h2 className="text-lg font-semibold wrap-anywhere">Welcome, {user.name}</h2>
        <p className="mt-2 wrap-anywhere text-slate-600">{user.email}</p>
      </Card>
      {requests.length === 0 ? <FirstSteps /> : <Attention requests={requests} />}
    </div>
  )
}

function FirstSteps() {
  return (
    <Card>
      <h2 className="text-lg font-semibold">Your first steps</h2>
      <ol className="mt-2 list-decimal space-y-1 pl-5 text-slate-600">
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

  return (
    <>
      <ul className="grid grid-cols-3 gap-2 sm:gap-4">
        <NumberLink show="overdue" number={overdue.length} />
        <NumberLink show="open" number={open.length} />
        <NumberLink show="in_progress" number={inProgress.length} />
      </ul>
      <div>
        <RecordList
          title="Overdue"
          emptyTitle="Nothing is overdue"
          emptyText="No unfinished request is past its due date."
        >
          {overdue.map((request) => (
            <RequestLink key={request.id} request={request} />
          ))}
        </RecordList>
      </div>
      <div>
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
    </>
  )
}

// A number that opens the Requests page with the same filter.
function NumberLink({ show, number }) {
  return (
    <li>
      <Link
        to={`/requests?show=${show}`}
        className="block rounded-lg border border-slate-200 bg-white px-2 py-4 text-center hover:bg-slate-100"
      >
        <span className="block text-2xl font-bold">{number}</span>
        <span className="text-accent underline">{FILTERS[show]}</span>
      </Link>
    </li>
  )
}
