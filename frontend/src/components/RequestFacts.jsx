import { showDate } from '../utils/dates.js'
import { PRIORITIES, STATUSES } from '../utils/requests.js'

// The status, priority, due date and tags of a request, without what is empty. "Overdue" always
// comes from the API. There are only spans here, because in a list this is inside a link.
export default function RequestFacts({ request }) {
  const { status, priority, due_date, overdue, tags } = request
  return (
    <span className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-slate-600">
      <span>{STATUSES[status]}</span>
      <span className={priority === 'high' ? 'font-bold' : ''}>{PRIORITIES[priority]} priority</span>
      {due_date && (
        <span className={overdue ? 'text-red-700' : ''}>Due {showDate(due_date)}</span>
      )}
      {overdue && <span className="rounded-md bg-red-700 px-2 text-white">Overdue</span>}
      {tags.map(({ id, name }) => (
        <span key={id} className="rounded-full bg-slate-100 px-3 wrap-anywhere">
          {name}
        </span>
      ))}
    </span>
  )
}
