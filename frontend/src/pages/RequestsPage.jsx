import { useSearchParams } from 'react-router'

import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import LoadState from '../components/LoadState.jsx'
import RecordList from '../components/RecordList.jsx'
import RequestLink from '../components/RequestLink.jsx'
import useLoad from '../hooks/useLoad.js'
import { listAllRequests, listTags } from '../services/api.js'
import { FILTERS } from '../utils/requests.js'

const NO_RESULT = {
  overdue: 'No overdue requests',
  open: 'No open requests',
  in_progress: 'No requests in progress',
  done: 'No done requests',
}

// All own requests. Only the address keeps the filters, such as ?show=overdue&tag=5. An unknown
// value counts as no filter. The API filters by "show", and the page itself by the tag.
export default function RequestsPage() {
  const [address, setAddress] = useSearchParams()
  const show = Object.hasOwn(FILTERS, address.get('show')) ? address.get('show') : ''
  const tags = useLoad(listTags)
  const requests = useLoad(listAllRequests, show)

  // Changes one filter and keeps the other. Each choice is a new step for the back button, but
  // not if it is already active.
  function choose(name, value) {
    const next = new URLSearchParams(address)
    if (value) next.set(name, value)
    else next.delete(name)
    if (next.toString() !== address.toString()) setAddress(next)
  }

  // Loads only what failed.
  function tryAgain() {
    if (tags.error) tags.tryAgain()
    if (requests.error) requests.tryAgain()
  }

  // Without the tags, the page cannot know if the tag in the address exists.
  if (!tags.data) return <LoadState error={tags.error} tryAgain={tryAgain} />

  const tag = tags.data.find(({ id }) => String(id) === address.get('tag'))

  // The buttons stay while the requests load, so the pressed one keeps the focus.
  return (
    <>
      <h2 className="text-lg font-semibold">Requests</h2>
      <div role="group" aria-label="Show" className="mt-4 flex flex-wrap gap-1 sm:gap-2">
        {[['', 'All'], ...Object.entries(FILTERS)].map(([value, word]) => (
          <Button
            key={value}
            kind={value === show ? 'main' : 'secondary'}
            narrow
            className=""
            aria-pressed={value === show}
            onClick={() => choose('show', value)}
          >
            {word}
          </Button>
        ))}
      </div>
      <div className="mb-6 sm:max-w-xs">
        <Field
          label="Tag"
          name="tag"
          required={false}
          value={tag?.id ?? ''}
          onChange={(event) => choose('tag', event.target.value)}
        >
          <option value="">All tags</option>
          {tags.data.map(({ id, name }) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </Field>
      </div>

      {requests.data ? (
        <RecordList {...emptyMessage(show, tag)}>
          {requests.data
            .filter((request) => !tag || request.tags.some(({ id }) => id === tag.id))
            .map((request) => (
              <RequestLink key={request.id} request={request} />
            ))}
        </RecordList>
      ) : (
        <LoadState error={requests.error} tryAgain={tryAgain} />
      )}
    </>
  )
}

function emptyMessage(show, tag) {
  if (!show && !tag) {
    return {
      emptyTitle: 'No requests yet',
      emptyText: 'A request is added on the page of its project. Open a client to find its projects.',
    }
  }

  const title = show ? NO_RESULT[show] : 'No requests'
  return {
    emptyTitle: tag ? `${title} with the tag ${tag.name}` : title,
    emptyText: 'Choose another filter to see your other requests.',
  }
}
