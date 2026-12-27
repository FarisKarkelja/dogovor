import { showDate } from '../utils/dates.js'
import { PRIORITIES, STATUSES } from '../utils/requests.js'

const LABELS = {
  open: 'bg-open text-ink',
  in_progress: 'bg-progress text-ink',
  done: 'bg-done text-ink',
  high: 'bg-ink text-white',
  overdue: 'bg-danger text-white',
  tag: 'bg-tag text-ink',
}

// The status, priority, due date and tags of a request, without what is empty. "Overdue" always
// comes from the API. There are only spans here, because in a list this is inside a link.
export default function RequestFacts({ request }) {
  const { status, priority, due_date, overdue, tags } = request
  return (
    <span className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-2 text-quiet in-data-dark:text-quiet-on-dark">
      <Label kind={status}>{STATUSES[status]}</Label>
      {priority === 'high' ? (
        <Label kind="high">High priority</Label>
      ) : (
        <span>{PRIORITIES[priority]} priority</span>
      )}
      {due_date && (
        <span className={overdue ? 'font-medium text-danger in-data-dark:text-yellow' : ''}>
          Due {showDate(due_date)}
        </span>
      )}
      {overdue && <Label kind="overdue">Overdue</Label>}
      {tags.map(({ id, name }) => (
        <Label key={id} kind="tag">
          {name}
        </Label>
      ))}
    </span>
  )
}

function Label({ kind, children }) {
  return (
    <span className={`rounded-full px-3 py-0.5 text-sm font-medium wrap-anywhere ${LABELS[kind]}`}>
      {children}
    </span>
  )
}
