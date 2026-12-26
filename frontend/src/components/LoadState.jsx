import { Link } from 'react-router'

import Button from './Button.jsx'
import Card from './Card.jsx'
import StatusMessage from './StatusMessage.jsx'

const LOADING = { title: 'Loading…', text: 'Getting your data.', dot: 'bg-slate-400 animate-pulse' }

// What a page shows until it has its data: that it is loading, or what went wrong.
// "record" is the word for what the page shows, such as "client". A list has none.
export default function LoadState({ error, tryAgain, record }) {
  if (!error) {
    return (
      <Card>
        <StatusMessage {...LOADING} />
      </Card>
    )
  }

  // The API answers 422 for a number that cannot be an id, such as 0.
  if (record && [404, 422].includes(error.status)) {
    // There is no list of all projects or notes, so a missing one leads to the clients too.
    const list = record === 'request' ? 'requests' : 'clients'
    return (
      <Card>
        <StatusMessage
          title="Not found"
          text={`This ${record} does not exist or was deleted.`}
          dot="bg-red-600"
        />
        <Link to={`/${list}`} className="mt-2 inline-block py-2 text-accent underline">
          Go to {list}
        </Link>
      </Card>
    )
  }

  return (
    <Card>
      <StatusMessage title="This page could not be loaded" text={error.message} dot="bg-red-600" />
      <Button onClick={tryAgain}>Try again</Button>
    </Card>
  )
}
