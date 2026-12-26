import { Link } from 'react-router'

import { ButtonLink } from './Button.jsx'
import Card from './Card.jsx'

// A list with its title and a button to add a record. An empty list says so, with the same button.
// The children are one <li> for each record, such as a RecordLink, made with map().
// A list where nothing can be added has no "addTo". A page with its own title leaves out "title".
export default function RecordList({ title, emptyTitle, emptyText, addWord, addTo, children }) {
  if (children.length === 0) {
    return (
      <Card>
        <h2 className="text-lg font-semibold wrap-anywhere">{emptyTitle}</h2>
        <p className="mt-2 text-slate-600">{emptyText}</p>
        {addTo && (
          <ButtonLink to={addTo} className="mt-4 w-full sm:w-auto">
            {addWord}
          </ButtonLink>
        )}
      </Card>
    )
  }

  return (
    <>
      {title && (
        <div className="mb-4 flex items-center justify-between gap-4">
          <h2 className="text-lg font-semibold">{title}</h2>
          {addTo && <ButtonLink to={addTo}>{addWord}</ButtonLink>}
        </div>
      )}
      <Card>
        <ul className="divide-y divide-slate-200">{children}</ul>
      </Card>
    </>
  )
}

// One record in the list. "detail" is a second line, which can be missing.
export function RecordLink({ to, name, detail }) {
  return (
    <li>
      <Link to={to} className="block py-3 wrap-anywhere">
        <span className="font-medium text-accent underline">{name}</span>
        {detail && <span className="block text-slate-600">{detail}</span>}
      </Link>
    </li>
  )
}
